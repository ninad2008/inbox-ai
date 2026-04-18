"""
Dependency injection for FastAPI
"""

from typing import Generator, Optional
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.email.imap_client import GmailIMAPClient
from app.email.smtp_client import GmailSMTPClient
from app.ai.ollama_processor import OllamaEmailProcessor


# Email reader dependency
def get_email_reader() -> Generator[Optional[GmailIMAPClient], None, None]:
    """
    Dependency to get email reader client.
    """
    client = None
    try:
        client = GmailIMAPClient(
            email_address=settings.email_address,
            password=settings.email_password,
            imap_server=settings.imap_server,
            imap_port=settings.imap_port
        )
        if client.connect():
            yield client
        else:
            yield None
    except Exception:
        yield None
    finally:
        if client:
            client.disconnect()


# Email sender dependency
def get_email_sender() -> Generator[Optional[GmailSMTPClient], None, None]:
    """
    Dependency to get email sender client.
    """
    client = None
    try:
        client = GmailSMTPClient(
            email_address=settings.email_address,
            password=settings.email_password,
            smtp_server=settings.smtp_server,
            smtp_port=settings.smtp_port
        )
        if client.connect():
            yield client
        else:
            yield None
    except Exception:
        yield None
    finally:
        if client:
            client.disconnect()


# AI processor dependency
def get_ai_processor() -> Generator[Optional[OllamaEmailProcessor], None, None]:
    """
    Dependency to get AI email processor.
    """
    processor = None
    try:
        processor = OllamaEmailProcessor(
            ollama_host=settings.ollama_host,
            model=settings.ollama_model
        )
        yield processor
    except Exception:
        yield None


# Health check dependency
def get_health_status(db: Session = Depends(get_db)) -> dict:
    """
    Check health of all services.
    """
    status_info = {
        "database": "healthy",
        "ollama": "unknown",
        "gmail_imap": "unknown",
        "gmail_smtp": "unknown"
    }
    
    # Check database
    try:
        db.execute("SELECT 1")
    except Exception:
        status_info["database"] = "unhealthy"
    
    # Check Ollama
    try:
        import requests
        response = requests.get(f"{settings.ollama_host}/api/tags", timeout=5)
        if response.status_code == 200:
            status_info["ollama"] = "healthy"
        else:
            status_info["ollama"] = "unhealthy"
    except Exception:
        status_info["ollama"] = "unhealthy"
    
    # Check Gmail IMAP
    try:
        client = GmailIMAPClient(
            email_address=settings.email_address,
            password=settings.email_password
        )
        if client.connect():
            status_info["gmail_imap"] = "healthy"
            client.disconnect()
        else:
            status_info["gmail_imap"] = "unhealthy"
    except Exception:
        status_info["gmail_imap"] = "unhealthy"
    
    # Check Gmail SMTP
    try:
        client = GmailSMTPClient(
            email_address=settings.email_address,
            password=settings.email_password
        )
        if client.connect():
            status_info["gmail_smtp"] = "healthy"
            client.disconnect()
        else:
            status_info["gmail_smtp"] = "unhealthy"
    except Exception:
        status_info["gmail_smtp"] = "unhealthy"
    
    return status_info