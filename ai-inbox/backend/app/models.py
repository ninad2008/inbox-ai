"""
SQLAlchemy database models
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON
from sqlalchemy.sql import func
from app.database import Base


class Email(Base):
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String, unique=True, index=True)
    uid = Column(Integer, index=True)
    sender = Column(String)
    sender_email = Column(String)
    recipients = Column(JSON, default=list)
    subject = Column(String)
    body = Column(Text)
    body_html = Column(Text, nullable=True)
    received_at = Column(DateTime(timezone=True))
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