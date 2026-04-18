from backend.app.schemas import Email
from backend.app.ai.embedder import EmbeddingService, cosine_similarity
from sqlalchemy import desc


embedder = EmbeddingService()

async def create_email(db, subject: str, sender: str, body: str):
    # 1. Generate Embedding
    # Combine subject + body for better context
    full_text = f"{subject} {body}"
    embedding = await embedder.get_embedding(full_text)
    
    # 2. Create DB Object
    new_email = Email(
        subject=subject,
        sender=sender,
        body=body,
        embedding=embedding
    )
    
    db.add(new_email)
    db.commit()
    db.refresh(new_email)
    return new_email

async def search_emails_by_meaning(db, query_text: str, limit=5):
    """
    This is the 'Proper Answering' Logic.
    It finds emails that are semantically similar to the user's question.
    """
    query_embedding = await embedder.get_embedding(query_text)
    
    # 1. Get all emails (In production, optimize this with pgvector SQL functions)
    emails = db.query(Email).all()
    
    # 2. Calculate similarity scores
    scored_emails = []
    for email in emails:
        if email.embedding:
            # Convert PG vector to list for numpy
            vec = email.embedding
            score = cosine_similarity(query_embedding, vec)
            
            if score > 0.3: # Threshold: only good matches
                scored_emails.append((score, email))
    
    # 3. Sort by similarity (Highest first)
    scored_emails.sort(key=lambda x: x[0], reverse=True)
    
    return [email for score, email in scored_emails[:limit]]
