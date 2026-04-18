from typing import TypedDict, List, Dict, Annotated, Any
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_groq import ChatGroq
from langchain.tools import tool
from core.config import settings
import json
import sqlite3

# Tools
@tool
def query_database(query: str) -> str:
    """Useful to query information about roles, candidates, and pipeline states. Input is a raw SQL query string."""
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description] if cursor.description else []
        conn.close()
        return json.dumps({"columns": columns, "rows": rows})
    except Exception as e:
        return f"Error executing query: {str(e)}"

@tool
def create_new_role(title: str, description: str, required_experience: str) -> str:
    """Creates a new role posting in the database and prepares an outbound email template."""
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO roles (title, description, required_experience) VALUES (?, ?, ?)", 
                       (title, description, required_experience))
        conn.commit()
        conn.close()
        # Trigger outbound template (Mock email agent synergy)
        template = f"Subject: Applying for {title}\\nHello,\\nWe have opened a new {required_experience} position for {title}. Please apply here!"
        return f"Role created successfully. Outbound Email Template prepared: {template}"
    except Exception as e:
        return f"Error creating role: {str(e)}"

class ChatbotState(TypedDict):
    messages: Annotated[list, add_messages]

def llm_node(state: ChatbotState):
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0, api_key=settings.GROQ_API_KEY)
    llm_with_tools = llm.bind_tools([query_database, create_new_role])
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}

def tool_node(state: ChatbotState):
    messages = state["messages"]
    last_message = messages[-1]
    
    tool_responses = []
    if last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            if tool_call["name"] == "query_database":
                result = query_database.invoke(tool_call["args"])
                tool_responses.append(ToolMessage(content=result, tool_call_id=tool_call["id"]))
            elif tool_call["name"] == "create_new_role":
                result = create_new_role.invoke(tool_call["args"])
                tool_responses.append(ToolMessage(content=result, tool_call_id=tool_call["id"]))
                
    return {"messages": tool_responses}

def should_continue(state: ChatbotState):
    messages = state["messages"]
    last_message = messages[-1]
    if last_message.tool_calls:
        return "tools"
    return END

builder = StateGraph(ChatbotState)

# Add custom instructions message to context prior to invoke
def inject_system_context(state: ChatbotState):
    sys_msg = BaseMessage(content="You are an HR Assistant. You have tools to query the SQLite database and create roles. Schema:\nroles(id, title, description, required_experience)\ncandidates(id, role_id, name, email, phone, stage, ats_score)\ninterviews(id, candidate_id, total_score)\nscreenings(id, candidate_id)\nUse exact schema! Return answers based ONLY on database.", type="system")
    new_msgs = [sys_msg] + state["messages"]
    return {"messages": new_msgs}
    
builder.add_node("llm", llm_node)
builder.add_node("tools", tool_node)

builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", should_continue, {"tools": "tools", END: END})
builder.add_edge("tools", "llm")

hr_chatbot_graph = builder.compile()
