import re
import logging
from backend.app.ai.ollama_client import OllamaClient

logger = logging.getLogger(__name__)

class EmailClassifier:
    def __init__(self):
        self.client = OllamaClient()

    def _prepare_smart_context(self, body: str, limit: int = 2000) -> str:
        """
        Keeps the start (context) and the end (action items/details) of a long email.
        """
        if len(body) <= limit:
            return body
        
        # Strategy: 40% from start, 60% from end
        head_chars = int(limit * 0.4)
        tail_chars = int(limit * 0.6)
        
        head = body[:head_chars]
        tail = body[-tail_chars:]
        
        return f"{head}\n\n... [Middle content truncated for analysis] ...\n\n{tail}"

    async def analyze_email(self, subject: str, sender: str, body: str) -> dict:
        
        # 1. OPTIMIZE CONTEXT
        safe_body = self._prepare_smart_context(body)

        # 2. IMPROVE PROMPT (Instructions FIRST, Data SECOND)
        system_prompt = """
        You are an intelligent email assistant. Analyze the email below.
        
        If the email contains a schedule, list the dates/times.
        If it is spam, say so clearly.
        If it is a general update, summarize the main point in ONE sentence.
        
        Return STRICTLY valid JSON with these keys:
        - "category": "Work" / "Personal" / "Spam" / "Newsletter" / "Schedule"
        - "urgency": integer 1-5
        - "summary": "Concise summary (max 20 words). Focus on action items."
        - "suggested_reply": "A very short, professional reply (2-3 sentences max)."
        """
        
        prompt = f"""
        Subject: {subject}
        Sender: {sender}
        
        Email Content:
        {safe_body}
        """

        # Combine System + Content
        full_prompt = f"{system_prompt}\n\n{prompt}"

        try:
            result = await self.client.generate(full_prompt)
            
            # 3. VALIDATION & FALLBACKS
            default_response = {
                "category": "Uncategorized",
                "urgency": 0,
                "summary": "Could not summarize due to length/complexity.",
                "suggested_reply": ""
            }
            
            return {**default_response, **result}

        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            return {
                "category": "Error",
                "urgency": 0,
                "summary": "Analysis failed.",
                "suggested_reply": ""
            }