"""
Database configuration and models
"""

from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import func
from typing import Optional
from datetime import datetime

from app.config import settings

# Create database engine
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()

# Database models
class Email(Base):
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String, unique=True, index=True)
    uid = Column(Integer, index=True)  # IMAP UID
    sender = Column(String)
    sender_email = Column(String)
    recipients = Column(JSON)
    subject = Column(String)
    body = Column(Text)
    body_html = Column(Text, nullable=True)
    received_at = Column(DateTime(timezone=True), server_default=func.now())
    read = Column(Boolean, default=False)
    category = Column(String, nullable=True)
    urgency = Column(Integer, default=3)
    ai_summary = Column(Text, nullable=True)
    ai_suggested_response = Column(Text, nullable=True)
    labels = Column(JSON, default=list)
    has_attachments = Column(Boolean, default=False)
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class EmailDraft(Base):
    __tablename__ = "email_drafts"
    
    id = Column(Integer, primary_key=True, index=True)
    thread_id = Column(String, nullable=True)
    to = Column(JSON)
    cc = Column(JSON, nullable=True)
    bcc = Column(JSON, nullable=True)
    subject = Column(String)
    body = Column(Text)
    ai_generated = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()