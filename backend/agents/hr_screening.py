from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from core.config import settings

class ScreeningResult(BaseModel):
    is_done: bool = Field(description="True if the HR round requires no more questions")
    next_question: str = Field(description="The next question to ask the candidate, if any.")
    extracted_data: Dict[str, str] = Field(description="Information extracted so far like notice_period, joining_date")

class ScreeningState(TypedDict):
    resume_text: str
    chat_history: List[Dict[str, str]]
    current_answer: str
    extracted_data: dict
    is_done: bool
    next_question: str

def screen(state: ScreeningState):
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0.3, api_key=settings.GOOGLE_API_KEY)
    llm_with_struct = llm.with_structured_output(ScreeningResult)
    
    prompt = f"""
    You are an HR Screening Agent. Your job is to gather strictly the following:
    - Notice Period
    - Expected Joining Date
    
    You have the candidate's resume. DO NOT ask details already in the resume.
    Resume:
    {state['resume_text']}
    
    Chat History so far:
    {state['chat_history']}
    
    Candidate's last answer:
    {state['current_answer']}
    
    Current Extracted Data:
    {state['extracted_data']}
    
    Evaluate the progress. Provide `is_done=True` if you have both notice period and joining date.
    Otherwise, provide the next question to ask, and update any extracted data.
    """
    
    result = llm_with_struct.invoke(prompt)
    
    new_chat = []
    if state["current_answer"]:
        new_chat.append({"role": "user", "content": state["current_answer"]})
    if result.next_question and not result.is_done:
        new_chat.append({"role": "assistant", "content": result.next_question})
        
    return {
        "extracted_data": {**state.get("extracted_data", {}), **result.extracted_data},
        "chat_history": state.get("chat_history", []) + new_chat,
        "is_done": result.is_done,
        "next_question": result.next_question
    }

builder = StateGraph(ScreeningState)
builder.add_node("screen", screen)
builder.add_edge(START, "screen")
builder.add_edge("screen", END)

screening_graph = builder.compile()
