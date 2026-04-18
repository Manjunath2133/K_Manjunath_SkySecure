# AI HR Recruitment Agent System

An end-to-end AI-powered Human Resources pipeline orchestrating resume ingestion, real-time technical interviews, contextual HR screenings, and automated interview scheduling using multi-agent stateful arrays.

## 🚀 System Architecture

```mermaid
graph TD
    %% Entities
    User((Candidate))
    HR((HR Team))
    
    %% API & Layout
    Frontend[Vanilla JS Dashboard]
    Backend[FastAPI Server]
    DB[(SQLite/SQLAlchemy\nLong-Term Memory)]
    
    %% Core Agents
    ATS[ATS Scoring Agent]
    TechInt[Technical Interview Agent]
    HRScreen[HR Screening Agent]
    Schedule[Scheduling & Email Agent]
    Chatbot[HR Chatbot Agent]
    
    %% Flows
    User -->|Upload Resume| Frontend
    Frontend -->|POST /upload| Backend
    Backend --> ATS
    
    ATS -->|Extracts entities\nCalculates Score > 80%| DB
    ATS -->|Passes Context| TechInt
    
    TechInt <-->|Real-time WS Q&A\n30s strict timer| User
    TechInt -->|Saves QA & Grades| DB
    TechInt -->|Passes Context| HRScreen
    
    HRScreen -->|Contextual non-redundant Qs| User
    HRScreen -->|Persists Responses| DB
    HRScreen -->|Passes Context| Schedule
    
    Schedule -->|Drafts Email / Cal Link| DB
    
    %% HR Interactions
    HR -->|Monitors Pipeline| Frontend
    Frontend <-->|WebSockets| Chatbot
    Chatbot -->|LangGraph Tool Calling| DB
    Chatbot -->|Triggers Outbound Email Template| Schedule
```

### 📸 Application Previews

<div align="center">
  <img src="assets/dashboard.png" alt="HR Dashboard UI" width="45%" style="margin-right: 5%;">
  <img src="assets/interview.png" alt="Technical Interview Websocket Timer" width="45%">
</div>
<br>
<div align="center">
  <img src="assets/candidate.png" alt="Candidate Portal" width="45%">
</div>

---

## 🛠 Technology Choices & Justification

| Technology | Role | Justification |
|------------|------|---------------|
| **Python & FastAPI** | Backend Server | *Mandatory constraint.* Ideal for high-performance Async I/O interactions, WebSocket integration for the 30-second strict interview timer, and seamless integration with Python LLM environments. |
| **LangGraph** | Multi-Agent Orchestration | *Mandatory constraint.* Allows true persistent state-machine loops via `TypedDict` structures. Prevents expensive context re-fetching across agents by caching `qa_history` and `resume_text` intrinsically inside the execution state. |
| **Vanilla JS & CSS3** | Frontend Dashboard | Opted out of React/heavy node deployments to ensure the code remains incredibly lightweight. Native Javascript allows total control over raw `WebSocket` instances without hook lifecycles intercepting payload timings. Employs modern `Glassmorphism` UI to exceed standard dashboard aesthetics. |
| **SQLite + aiosqlite** | Long-Term Persistent Memory | Avoided complex PostgreSQL environments so that setup is incredibly portable for review! Deeply integrated with `SQLAlchemy` async sessions, allowing agents to natively track role definitions and resume stages seamlessly. |
| **Groq (`llama-3.3-70b`) & Gemini (`flash`)**| LLM Engines | Blended architecture. Used Groq for the Chatbot to resolve restrictive 429 Quota Exhaustions during high-throughput RAG/Tool calling. Employed Google Gemini's context-window depth for reading/parsing deep Resume PDFs and enforcing strict JSON output structures (`with_structured_output`). |

---

## ⚙️ Setup & Execution Instructions

### 1. Database & Backend Configuration
Clone the repository and spin up a lightweight virtual environment to install the unified dependencies.

```bash
# 1. Enter Backend Directory
cd backend

# 2. Create and Activate Virtual Environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install Requirements
pip install -r requirements.txt

# 4. Environment Variables
# Create a .env file locally inside the /backend directory explicitly:
touch .env
```
Paste both of these keys into the `.env` file (you must provide your own API Keys for Google and Groq):
```env
GOOGLE_API_KEY="AIzaSyYourGoogleKeyHere..."
GROQ_API_KEY="gsk_YourGroqKeyHere..."
```

*(Note: SQLite is embedded and builds itself!)*

### 2. Ignite the Applications
You will need **two separate terminal windows** open continuously to serve the two interfaces simultaneously.

**Terminal 1 (The AI Brain):**
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```
*Wait for `INFO: Application startup complete` to ensure the Database schemas successfully initialized.*

**Terminal 2 (The Interface):**
```bash
cd frontend
python3 -m http.server 3000
```

Open a web browser and navigate to exactly **`http://localhost:3000`**.

---

## 🧭 Functional Pipeline Walkthrough

If the Database initialized cleanly, it will **instantly pre-seed** four highly-diverse mockup roles (Data Scientist, DevOps, etc.) into the architecture.

1. **Upload Phase:** Open the "Candidate Portal" tab and upload your real Resume (PDF format). The `ATS Scoring Agent` will grade it against the role in the background.
2. **Technical Interview:** If you exceed the 80% boundary logically, the UI hides everything and locks you into a Dual-Way WebSocket with the `Technical Interview Agent` using an aggressively monitored 30-Second JS countdown.
3. **HR Screening:** (Seamless continuation) It explicitly restricts the AI from asking questions it parses off your PDF (like education status) and targets only hidden human-layers (notice period).
4. **Dashboard Filtering:** Open the HR Dashboard tab. It supports filtering and natively queries the SQLite memory to showcase candidates and final scores!
5. **Chatbot Operations:** Tap into the "HR AI Assistant" fixed to the right screen. 
   - Ask it about your profile ("Who scored highest for Data Scientist?").
   - Test Tool Calling: *"Create a new role for a Lead Android Developer targeting senior experience"*. It will instantly formulate the role, update the DB, format an outbound email template draft dynamically, and update the Candidate Portal dropdown!
