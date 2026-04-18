from sqlalchemy import Column, Integer, String, Text, DateTime, Float
from sqlalchemy.dialects.postgresql import VECTOR
from datetime import datetime
from backend.app.database import Base

class Email(Base):
    __tablename__ = "emails"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String, index=True)
    sender = Column(String)
    body = Column(Text)
    date = Column(DateTime, default=datetime.utcnow)
    
    # AI Data (Previous fields)
    category = Column(String, default="uncategorized")
    urgency = Column(Integer, default=0)
    ai_summary = Column(Text)
    suggested_reply = Column(Text)

    # --- THE "PROPER" AI FIELD ---
    # We store the embedding (list of floats) representing the meaning of the email.
    # 768 dimensions is standard for most local models.
    embedding = Column(VECTOR(768), nullable=True)