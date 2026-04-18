from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, JSON, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from core.db import Base

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(Text)
    required_experience = Column(String) # junior, mid, senior
    created_at = Column(DateTime, default=datetime.utcnow)

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"))
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    phone = Column(String)
    resume_text = Column(Text)
    stage = Column(String, default="ATS Review") # ATS Review, Technical Interview, HR Screening, Offer, Rejected
    ats_score = Column(Float, default=0.0)
    ats_reasoning = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    role = relationship("Role", backref="candidates")
    interviews = relationship("InterviewRound", back_populates="candidate")
    screenings = relationship("ScreeningRound", back_populates="candidate")

class InterviewRound(Base):
    __tablename__ = "interviews"
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"))
    qa_history = Column(JSON) # List of {"question": "...", "answer": "...", "score": 10, "reasoning": "..."}
    total_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    candidate = relationship("Candidate", back_populates="interviews")

class ScreeningRound(Base):
    __tablename__ = "screenings"
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"))
    screening_data = Column(JSON) # Notice period, joining date, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    
    candidate = relationship("Candidate", back_populates="screenings")
