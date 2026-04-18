from typing import TypedDict, Annotated, Dict, Any
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from core.config import settings
import json

class ATSResult(BaseModel):
    score: float = Field(description="The ATS score from 0 to 100 based on fit to the job description.")
    reasoning: str = Field(description="Detailed reasoning for the score.")
    candidate_name: str = Field(description="Extracted candidate name.")
    candidate_email: str = Field(description="Extracted candidate email.")
    candidate_phone: str = Field(description="Extracted candidate phone number.")

class ATSState(TypedDict):
    resume_text: str
    job_description: str
    result: ATSResult
    passed: bool

def parse_and_score(state: ATSState):
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0, api_key=settings.GOOGLE_API_KEY)
    llm_with_struct = llm.with_structured_output(ATSResult)
    
    prompt = f"""
    You are an expert ATS (Applicant Tracking System) bot. 
    Review the following resume against the job description.
    
    Job Description:
    {state['job_description']}
    
    Resume:
    {state['resume_text']}
    
    Extract the candidate's name, email, and phone.
    Evaluate the resume for skill matching, experience alignment, and keyword relevance.
    Provide a score between 0 and 100.
    """
    
    result = llm_with_struct.invoke(prompt)
    
    return {
        "result": result,
        "passed": result.score >= 80.0
    }

def route_ats(state: ATSState):
    if state["passed"]:
        return "pass"
    return "fail"

builder = StateGraph(ATSState)
builder.add_node("parse_and_score", parse_and_score)
builder.add_edge(START, "parse_and_score")
builder.add_conditional_edges("parse_and_score", route_ats, {"pass": END, "fail": END})

ats_graph = builder.compile()
