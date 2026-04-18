from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from core.config import settings

class EvalResult(BaseModel):
    score: float = Field(description="Score from 0 to 10 based on the correctness of the answer.")
    reasoning: str = Field(description="Reasoning for why the score was given.")

class InterState(TypedDict):
    experience_level: str
    qa_history: List[Dict[str, str]]
    current_question: str
    current_answer: str
    evaluations: List[Dict[str, Any]]
    turn_count: int

def generate_question(state: InterState):
    if state["turn_count"] >= 3:
        return {"current_question": "DONE"}
        
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0.7, api_key=settings.GOOGLE_API_KEY)
    
    prompt = f"""
    You are a technical interviewer for a software engineering position.
    The candidate's experience level is: {state['experience_level']}.
    Current Q&A history: {state['qa_history']}
    
    Generate the next technical question. It should take less than 30 seconds to answer concisely.
    Only return the question text.
    """
    
    question = llm.invoke(prompt).content.strip()
    return {"current_question": question}

def evaluate_answer(state: InterState):
    if state["current_question"] == "DONE" or not state["current_answer"]:
        return {}
        
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0, api_key=settings.GOOGLE_API_KEY)
    llm_with_struct = llm.with_structured_output(EvalResult)
    
    prompt = f"""
    Evaluate the candidate's answer to the following technical question.
    Question: {state['current_question']}
    Answer: {state['current_answer']}
    
    Provide a score (0 to 10) and reasoning.
    """
    
    eval_result = llm_with_struct.invoke(prompt)
    
    new_qa = {
        "question": state["current_question"],
        "answer": state["current_answer"],
        "score": eval_result.score,
        "reasoning": eval_result.reasoning
    }
    
    return {
        "evaluations": state.get("evaluations", []) + [new_qa],
        "qa_history": state.get("qa_history", []) + [{"Q": state["current_question"], "A": state["current_answer"]}],
        "turn_count": state.get("turn_count", 0) + 1,
        "current_answer": "",
        "current_question": ""
    }

def should_continue(state: InterState):
    if state["current_question"] == "DONE":
        return END
    # Stop before generating answer if waiting for user
    if state["current_question"] and not state["current_answer"]:
        return END
    return "generate_question"

builder = StateGraph(InterState)
builder.add_node("evaluate_answer", evaluate_answer)
builder.add_node("generate_question", generate_question)

builder.add_edge(START, "evaluate_answer")
builder.add_conditional_edges("evaluate_answer", should_continue, {END: END, "generate_question": "generate_question"})
builder.add_edge("generate_question", END)

interview_graph = builder.compile()
