from fastapi import FastAPI, Depends, UploadFile, File, Form, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from core.db import get_db, init_db
from core.models import Role, Candidate, InterviewRound, ScreeningRound
from pydantic import BaseModel

class RoleCreate(BaseModel):
    title: str
    description: str
    required_experience: str

app = FastAPI(title="HR Recruitment Agent System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def on_startup():
    await init_db()
    # Create test role if not exists
    async for db in get_db():
        result = await db.execute(select(Role))
        roles = result.scalars().all()
        if not roles:
            dummy_roles = [
                Role(
                    title="AI/Backend Engineer",
                    description="We are looking for a Python backend engineer with LangGraph and FastAPI experience for AI orchestration.",
                    required_experience="mid"
                ),
                Role(
                    title="Frontend Developer",
                    description="Require a skilled Frontend Engineer proficient in Vanilla JavaScript, CSS Glassmorphism, and responsive design.",
                    required_experience="junior"
                ),
                Role(
                    title="Data Scientist",
                    description="Seeking a Senior Data Scientist to architect data pipelines and fine-tune large language models.",
                    required_experience="senior"
                ),
                Role(
                    title="DevOps Engineer",
                    description="Looking for an experienced DevOps Engineer to manage AWS/GCP deployments, Docker, and CI/CD pipelines.",
                    required_experience="mid"
                )
            ]
            db.add_all(dummy_roles)
            await db.commit()
        break

@app.get("/")
def read_root():
    return {"status": "ok", "message": "HR Recruitment Agent API"}

@app.get("/roles")
async def get_roles(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Role))
    return result.scalars().all()

@app.post("/roles")
async def create_role(role_data: RoleCreate, db: AsyncSession = Depends(get_db)):
    role = Role(
        title=role_data.title,
        description=role_data.description,
        required_experience=role_data.required_experience
    )
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return role

@app.get("/candidates")
async def get_candidates(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Candidate))
    return result.scalars().all()

@app.delete("/candidates/{candidate_id}")
async def delete_candidate(candidate_id: int, db: AsyncSession = Depends(get_db)):
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        return {"error": "Candidate not found"}
    
    # Explicitly clear dependent rounds to prevent Foreign Key constraints
    await db.execute(InterviewRound.__table__.delete().where(InterviewRound.candidate_id == candidate_id))
    await db.execute(ScreeningRound.__table__.delete().where(ScreeningRound.candidate_id == candidate_id))
    
    await db.delete(candidate)
    await db.commit()
    return {"status": "deleted"}

# Agent imports
from agents.ats_agent import ats_graph, ATSState
from agents.technical_interview import interview_graph, InterState
from agents.hr_screening import screening_graph, ScreeningState
from agents.scheduler import scheduler_graph, SchedulerState
from agents.hr_chatbot import hr_chatbot_graph, ChatbotState
from langchain_core.messages import HumanMessage
import io
import json
import pypdf

@app.post("/upload_resume")
async def upload_resume(
    role_id: int = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    content = await file.read()
    
    # Parse PDF
    pdf_reader = pypdf.PdfReader(io.BytesIO(content))
    resume_text = ""
    for page in pdf_reader.pages:
        resume_text += page.extract_text() + "\n"
        
    role = await db.get(Role, role_id)
    if not role:
        return {"error": "Role not found"}
        
    # Run ATS Agent
    state = ATSState(resume_text=resume_text, job_description=role.description, result=None, passed=False)
    final_state = ats_graph.invoke(state)
    
    result = final_state["result"]
    passed = final_state["passed"]
    stage = "Technical Interview" if passed else "Rejected"
    
    candidate = Candidate(
        role_id=role_id,
        name=result.candidate_name,
        email=result.candidate_email,
        phone=result.candidate_phone,
        resume_text=resume_text,
        stage=stage,
        ats_score=result.score,
        ats_reasoning=result.reasoning
    )
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
    
    return {"candidate_id": candidate.id, "passed": passed, "score": result.score, "reasoning": result.reasoning}

@app.websocket("/ws/interview/{candidate_id}")
async def websocket_interview(websocket: WebSocket, candidate_id: int, db: AsyncSession = Depends(get_db)):
    await websocket.accept()
    candidate = await db.get(Candidate, candidate_id)
    role = await db.get(Role, candidate.role_id)
    
    state = InterState(
        experience_level=role.required_experience,
        qa_history=[],
        current_question="",
        current_answer="",
        evaluations=[],
        turn_count=0
    )
    
    try:
        while state["turn_count"] < 3:
            # Generate question
            state = interview_graph.invoke(state)
            
            if state["current_question"] == "DONE":
                break
                
            await websocket.send_json({"type": "question", "content": state["current_question"]})
            
            # Wait for answer within 30s
            response = await websocket.receive_text()
            data = json.loads(response)
            
            if data.get("type") == "timeout":
                state["current_answer"] = "No answer provided within 30 seconds."
            else:
                state["current_answer"] = data.get("content", "")
                
            # Evaluate answer via graph
            state = interview_graph.invoke(state)
            
        # Save to DB
        total_score = sum(ev["score"] for ev in state["evaluations"]) / max(1, len(state["evaluations"]))
        interview = InterviewRound(
            candidate_id=candidate.id,
            qa_history=state["evaluations"],
            total_score=total_score
        )
        candidate.stage = "HR Screening"
        db.add(interview)
        await db.commit()

        await websocket.send_json({"type": "end", "content": f"Interview Completed. Final Score: {total_score:.1f}/10!"})
        
    except WebSocketDisconnect:
        pass

@app.post("/screening/{candidate_id}")
async def conduct_screening(candidate_id: int, db: AsyncSession = Depends(get_db)):
    candidate = await db.get(Candidate, candidate_id)
    
    # Initialize screening graph
    state = ScreeningState(
        resume_text=candidate.resume_text,
        chat_history=[],
        current_answer="",
        extracted_data={},
        is_done=False,
        next_question=""
    )
    state = screening_graph.invoke(state)
    
    # Save the initial question in ScreeningRound conceptually
    # (For a real system this would be a WS endpoint, but REST is fine for demonstration of difference)
    scr = ScreeningRound(candidate_id=candidate.id, screening_data=state["extracted_data"])
    db.add(scr)
    await db.commit()
    
    return {"message": "Screening initiated", "next_question": state["next_question"]}

@app.websocket("/ws/hr_chatbot")
async def hr_chatbot(websocket: WebSocket):
    await websocket.accept()
    state = ChatbotState(messages=[])
    
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            
            state["messages"].append(HumanMessage(content=payload["query"]))
            state = hr_chatbot_graph.invoke(state)
            
            await websocket.send_json({"type": "response", "content": state["messages"][-1].content})
    except WebSocketDisconnect:
        pass
