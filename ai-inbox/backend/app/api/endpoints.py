"""
API endpoints for AI Inbox
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

from app.database import get_db, Email, EmailDraft
from app.ai.ollama_processor import create_email_processor
from app.email.imap_client import create_gmail_client
from app.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

# Email endpoints
@router.get("/emails")
async def get_emails(
    skip: int = 0,
    limit: int = 50,
    unread_only: bool = False,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get emails with pagination and filtering.
    """
    query = db.query(Email)
    
    if unread_only:
        query = query.filter(Email.read == False)
    
    if category:
        query = query.filter(Email.category == category)
    
    emails = query.order_by(Email.received_at.desc()).offset(skip).limit(limit).all()
    
    return {
        "emails": emails,
        "count": len(emails),
        "skip": skip,
        "limit": limit,
        "total": db.query(Email).count()
    }

@router.get("/emails/{email_id}")
async def get_email(email_id: int, db: Session = Depends(get_db)):
    """
    Get a specific email by ID.
    """
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    return email

@router.post("/emails/fetch")
async def fetch_emails(
    background_tasks: BackgroundTasks,
    limit: int = 10,
    unread_only: bool = True
):
    """
    Trigger email fetching from Gmail.
    Runs in background.
    """
    background_tasks.add_task(fetch_emails_task, limit, unread_only)
    return {"message": "Email fetch started in background", "limit": limit, "unread_only": unread_only}

@router.post("/emails/{email_id}/analyze")
async def analyze_email(
    email_id: int,
    db: Session = Depends(get_db)
):
    """
    Analyze an email with AI.
    """
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Create processor
    processor = create_email_processor()
    if not processor:
        raise HTTPException(status_code=503, detail="AI processor not available")
    
    # Prepare email data for analysis
    email_data = {
        "subject": email.subject,
        "sender": email.sender,
        "body": email.body,
        "sender_address": email.sender_email
    }
    
    # Process with AI
    result = processor.process_email(email_data)
    
    if result.get("processing_success"):
        # Update email with AI analysis
        email.category = result["category"]
        email.urgency = result["urgency"]
        email.ai_summary = result.get("summary", "")
        email.ai_suggested_response = result.get("suggested_reply", "")
        email.processed = True
        db.commit()
        
        return {
            "message": "Email analyzed successfully",
            "analysis": result
        }
    else:
        raise HTTPException(
            status_code=500,
            detail=f"AI analysis failed: {result.get('error_message', 'Unknown error')}"
        )

@router.post("/emails/{email_id}/reply/suggest")
async def suggest_reply(
    email_id: int,
    db: Session = Depends(get_db)
):
    """
    Generate a suggested reply for an email.
    """
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    processor = create_email_processor()
    if not processor:
        raise HTTPException(status_code=503, detail="AI processor not available")
    
    email_data = {
        "subject": email.subject,
        "sender": email.sender,
        "body": email.body
    }
    
    reply = processor.generate_reply_only(email_data)
    
    if reply:
        # Create a draft
        draft = EmailDraft(
            thread_id=f"thread_{email_id}",
            to=[email.sender_email] if email.sender_email else [],
            subject=f"Re: {email.subject}",
            body=reply,
            ai_generated=True
        )
        db.add(draft)
        db.commit()
        
        return {
            "message": "Reply generated successfully",
            "draft_id": draft.id,
            "reply": reply
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to generate reply")

@router.post("/emails/batch/analyze")
async def batch_analyze_emails(
    email_ids: List[int],
    db: Session = Depends(get_db)
):
    """
    Analyze multiple emails in batch.
    """
    processor = create_email_processor()
    if not processor:
        raise HTTPException(status_code=503, detail="AI processor not available")
    
    results = []
    for email_id in email_ids:
        email = db.query(Email).filter(Email.id == email_id).first()
        if email and not email.processed:
            email_data = {
                "subject": email.subject,
                "sender": email.sender,
                "body": email.body
            }
            
            result = processor.process_email(email_data)
            if result.get("processing_success"):
                email.category = result["category"]
                email.urgency = result["urgency"]
                email.ai_summary = result.get("summary", "")
                email.ai_suggested_response = result.get("suggested_reply", "")
                email.processed = True
                results.append({
                    "email_id": email_id,
                    "success": True,
                    "category": result["category"],
                    "urgency": result["urgency"]
                })
            else:
                results.append({
                    "email_id": email_id,
                    "success": False,
                    "error": result.get("error_message", "Unknown error")
                })
    
    db.commit()
    
    return {
        "message": "Batch analysis completed",
        "results": results,
        "total": len(results),
        "successful": sum(1 for r in results if r["success"])
    }

# Draft endpoints
@router.get("/drafts")
async def get_drafts(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    Get email drafts.
    """
    drafts = db.query(EmailDraft).order_by(EmailDraft.updated_at.desc()).offset(skip).limit(limit).all()
    return drafts

@router.get("/drafts/{draft_id}")
async def get_draft(draft_id: int, db: Session = Depends(get_db)):
    """
    Get a specific draft.
    """
    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft

@router.post("/drafts")
async def create_draft(
    draft_data: dict,
    db: Session = Depends(get_db)
):
    """
    Create a new email draft.
    """
    draft = EmailDraft(**draft_data)
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft

@router.put("/drafts/{draft_id}")
async def update_draft(
    draft_id: int,
    draft_data: dict,
    db: Session = Depends(get_db)
):
    """
    Update an existing draft.
    """
    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    
    for key, value in draft_data.items():
        setattr(draft, key, value)
    
    db.commit()
    db.refresh(draft)
    return draft

@router.delete("/drafts/{draft_id}")
async def delete_draft(draft_id: int, db: Session = Depends(get_db)):
    """
    Delete a draft.
    """
    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    
    db.delete(draft)
    db.commit()
    return {"message": "Draft deleted successfully"}

# System endpoints
@router.get("/system/status")
async def system_status():
    """
    Get system status and health.
    """
    processor = create_email_processor()
    
    return {
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "ollama": {
                "available": processor is not None,
                "model": settings.ollama_model if processor else None
            },
            "database": "connected",
            "gmail": "configured" if settings.email_address and settings.email_password else "not_configured"
        },
        "config": {
            "max_emails_per_fetch": settings.max_emails_per_fetch,
            "ai_response_enabled": settings.ai_response_enabled
        }
    }

# Background task for email fetching
async def fetch_emails_task(limit: int = 10, unread_only: bool = True):
    """
    Background task to fetch emails from Gmail.
    """
    logger.info(f"Starting background email fetch (limit: {limit}, unread_only: {unread_only})")
    
    try:
        # Create Gmail client
        client = create_gmail_client(
            email_address=settings.email_address,
            password=settings.email_password,
            imap_server=settings.imap_server,
            imap_port=settings.imap_port
        )
        
        if not client:
            logger.error("Failed to create Gmail client")
            return
        
        # Fetch emails
        emails = client.fetch_unread_emails(limit=limit) if unread_only else client.fetch_recent_emails(limit=limit)
        
        # Get database session
        from app.database import SessionLocal
        db = SessionLocal()
        
        try:
            for email_data in emails:
                # Check if email already exists
                existing = db.query(Email).filter(Email.message_id == email_data.get('message_id')).first()
                if not existing:
                    # Create new email record
                    email = Email(
                        message_id=email_data.get('message_id'),
                        uid=email_data.get('id'),
                        sender=email_data.get('sender'),
                        sender_email=email_data.get('sender_address'),
                        recipients=email_data.get('to', []),
                        subject=email_data.get('subject'),
                        body=email_data.get('body'),
                        received_at=email_data.get('date_received'),
                        has_attachments=email_data.get('has_attachments', False)
                    )
                    db.add(email)
            
            db.commit()
            logger.info(f"Fetched {len(emails)} emails from Gmail")
            
        finally:
            db.close()
            client.disconnect()
            
    except Exception as e:
        logger.error(f"Error in background email fetch: {e}")



@router.post("/emails/{email_id}/send-reply")
async def send_email_reply(
    email_id: int,
    reply_text: str,
    customize_subject: bool = True,
    db: Session = Depends(get_db)
):
    """
    Send a reply to an email.
    """
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Create SMTP client
    from app.email.smtp_client import get_smtp_client_from_settings
    smtp_client = get_smtp_client_from_settings()
    
    if not smtp_client:
        raise HTTPException(status_code=503, detail="SMTP client not available")
    
    # Prepare email data
    email_data = {
        "sender_address": email.sender_email,
        "sender": email.sender,
        "subject": email.subject
    }
    
    # Send reply
    success = smtp_client.send_ai_generated_reply(
        original_email=email_data,
        ai_suggested_reply=reply_text,
        customize=customize_subject
    )
    
    smtp_client.disconnect()
    
    if success:
        # Update email as replied
        email.replied = True
        email.replied_at = datetime.now()
        db.commit()
        
        return {"message": "Reply sent successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to send reply")

@router.post("/emails/send")
async def send_email(
    to_email: str,
    subject: str,
    body: str,
    cc: Optional[str] = None,
    bcc: Optional[str] = None
):
    """
    Send a new email.
    """
    from app.email.smtp_client import get_smtp_client_from_settings
    smtp_client = get_smtp_client_from_settings()
    
    if not smtp_client:
        raise HTTPException(status_code=503, detail="SMTP client not available")
    
    success = smtp_client.send_reply(
        to_email=to_email,
        subject=subject,
        body=body,
        cc=cc,
        bcc=bcc
    )
    
    smtp_client.disconnect()
    
    if success:
        return {"message": "Email sent successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to send email")