from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
import asyncio
from core.config import settings

class EmailPayload(BaseModel):
    candidate_email: str = Field(description="Email address of the candidate")
    subject: str = Field(description="Subject of the email.")
    body: str = Field(description="Body of the email. Include dummy meeting link generated.")

class SchedulerState(TypedDict):
    candidate_name: str
    candidate_email: str
    hr_email: str
    availability: str
    action_taken: str

async def draft_and_send(state: SchedulerState):
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0, api_key=settings.GOOGLE_API_KEY)
    llm_with_struct = llm.with_structured_output(EmailPayload)
    
    prompt = f"""
    You are an automated scheduling agent. 
    Candidate Name: {state['candidate_name']}
    Candidate Email: {state['candidate_email']}
    Availability: {state['availability']}
    
    Generate an Interview Confirmation Email for the candidate including a mock Google Meet link.
    """
    
    email_payload = await llm_with_struct.ainvoke(prompt)
    
    # Mock Async Email sending
    await asyncio.sleep(1) # Simulating I/O
    print(f"--- MOCK EMAIL SENT ---")
    print(f"TO: {email_payload.candidate_email}, CC: {state['hr_email']}")
    print(f"SUBJECT: {email_payload.subject}")
    print(f"BODY:\n{email_payload.body}")
    print(f"-----------------------")
    
    return {"action_taken": "email_dispatched"}


builder = StateGraph(SchedulerState)
builder.add_node("draft_and_send", draft_and_send)
builder.add_edge(START, "draft_and_send")
builder.add_edge("draft_and_send", END)

scheduler_graph = builder.compile()
