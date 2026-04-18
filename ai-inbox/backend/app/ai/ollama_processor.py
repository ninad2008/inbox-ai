"""
Ollama AI Email Processor Module
Processes emails using local Ollama LLM (llama3 model)
"""

import json
import logging
import time
from typing import Dict, Any, Optional, Tuple
import requests
from requests.exceptions import RequestException

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class OllamaEmailProcessor:
    """Process emails using Ollama LLM for categorization and response generation."""
    
    def __init__(
        self,
        ollama_host: str = "http://localhost:11434",
        model: str = "llama3",
        timeout: int = 30,
        max_retries: int = 3
    ):
        """
        Initialize Ollama email processor.
        
        Args:
            ollama_host: Ollama server URL
            model: Model name to use
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries for failed requests
        """
        self.ollama_host = ollama_host.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        
        # Test connection on initialization
        self._test_connection()
    
    def _test_connection(self) -> bool:
        """Test connection to Ollama server."""
        try:
            response = self.session.get(
                f"{self.ollama_host}/api/tags",
                timeout=self.timeout
            )
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m.get('name', '') for m in models]
                
                if self.model in model_names:
                    logger.info(f"Connected to Ollama. Model '{self.model}' is available.")
                    return True
                else:
                    logger.warning(f"Model '{self.model}' not found. Available models: {model_names}")
                    return False
            else:
                logger.error(f"Failed to connect to Ollama: HTTP {response.status_code}")
                return False
                
        except RequestException as e:
            logger.error(f"Failed to connect to Ollama server at {self.ollama_host}: {e}")
            logger.info("Make sure Ollama is running: 'ollama serve'")
            return False
    
    def _call_ollama(self, prompt: str, system_prompt: Optional[str] = None) -> Optional[str]:
        """
        Call Ollama API with a prompt.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            
        Returns:
            Response text or None if failed
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "top_p": 0.9,
                "num_predict": 512
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Calling Ollama API (attempt {attempt + 1}/{self.max_retries})")
                
                response = self.session.post(
                    f"{self.ollama_host}/api/generate",
                    json=payload,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get('response', '').strip()
                else:
                    logger.warning(f"Ollama API returned HTTP {response.status_code}: {response.text}")
                    
            except RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
            
            # Exponential backoff
            if attempt < self.max_retries - 1:
                wait_time = 2 ** attempt
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
        
        logger.error(f"Failed to get response from Ollama after {self.max_retries} attempts")
        return None
    
    def _extract_json_from_response(self, response: str) -> Optional[Dict[str, Any]]:
        """
        Extract JSON from LLM response, handling markdown code blocks.
        
        Args:
            response: LLM response text
            
        Returns:
            Parsed JSON dictionary or None if extraction fails
        """
        if not response:
            return None
        
        # Try to find JSON in markdown code blocks
        import re
        
        # Pattern for JSON code blocks
        json_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
        match = re.search(json_pattern, response, re.DOTALL)
        
        if match:
            json_str = match.group(1)
        else:
            # Try to find JSON without code blocks
            json_pattern = r'(\{.*\})'
            match = re.search(json_pattern, response, re.DOTALL)
            if match:
                json_str = match.group(1)
            else:
                json_str = response
        
        try:
            # Clean up the JSON string
            json_str = json_str.strip()
            
            # Parse JSON
            result = json.loads(json_str)
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from response: {e}")
            logger.debug(f"Raw response: {response}")
            logger.debug(f"Attempted to parse: {json_str[:200]}...")
            return None
    
    def process_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process an email through Ollama to get categorization and suggested reply.
        
        Args:
            email_data: Dictionary containing email information with keys:
                - subject: Email subject
                - sender: Sender email/name
                - body: Email body text
                - sender_address: Sender email address (optional)
                
        Returns:
            Dictionary with:
                - category: Email category
                - urgency: Urgency level (1-5)
                - suggested_reply: AI-generated reply
                - summary: Brief summary (optional)
                - processing_success: Boolean indicating success
                - error_message: Error message if any
        """
        # Default response
        default_response = {
            "category": "general",
            "urgency": 3,
            "suggested_reply": "",
            "summary": "",
            "processing_success": False,
            "error_message": ""
        }
        
        # Validate input
        required_fields = ['subject', 'sender', 'body']
        for field in required_fields:
            if field not in email_data:
                default_response["error_message"] = f"Missing required field: {field}"
                return default_response
        
        try:
            # Prepare email content for the prompt
            subject = email_data.get('subject', '(No Subject)')
            sender = email_data.get('sender', 'Unknown')
            body = email_data.get('body', '')
            
            # Truncate very long emails to avoid token limits
            max_body_length = 2000
            if len(body) > max_body_length:
                body = body[:max_body_length] + "... [truncated]"
                logger.info(f"Email body truncated to {max_body_length} characters")
            
            # System prompt for consistent formatting
            system_prompt = """You are an AI email assistant. Analyze emails and provide:
1. Category: One of: work, personal, newsletter, promotion, spam, important, social, other
2. Urgency: Number 1-5 where 1=lowest, 5=highest
3. Suggested Reply: A professional, concise reply
4. Summary: Brief 1-2 sentence summary

Always respond with valid JSON in this exact format:
{
    "category": "category_name",
    "urgency": number,
    "suggested_reply": "your suggested reply here",
    "summary": "brief summary here"
}"""
            
            # User prompt with email content
            user_prompt = f"""Analyze this email:

FROM: {sender}
SUBJECT: {subject}
BODY:
{body}

Provide analysis in JSON format as specified."""
            
            # Call Ollama
            logger.info(f"Processing email: {subject[:50]}...")
            response = self._call_ollama(user_prompt, system_prompt)
            
            if not response:
                default_response["error_message"] = "Failed to get response from Ollama"
                return default_response
            
            # Extract JSON from response
            result = self._extract_json_from_response(response)
            
            if not result:
                default_response["error_message"] = "Failed to parse JSON response from Ollama"
                return default_response
            
            # Validate and normalize the response
            processed_result = self._validate_and_normalize_result(result)
            processed_result["processing_success"] = True
            
            logger.info(f"Email processed successfully. Category: {processed_result.get('category')}, "
                       f"Urgency: {processed_result.get('urgency')}")
            
            return processed_result
            
        except Exception as e:
            logger.error(f"Error processing email: {e}", exc_info=True)
            default_response["error_message"] = str(e)
            return default_response
    
    def _validate_and_normalize_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and normalize the Ollama response.
        
        Args:
            result: Raw result from Ollama
            
        Returns:
            Normalized and validated result
        """
        normalized = {
            "category": "other",
            "urgency": 3,
            "suggested_reply": "",
            "summary": ""
        }
        
        # Validate category
        valid_categories = ["work", "personal", "newsletter", "promotion", 
                           "spam", "important", "social", "other"]
        
        category = result.get("category", "").lower().strip()
        if category in valid_categories:
            normalized["category"] = category
        else:
            # Try to map similar categories
            category_map = {
                "business": "work",
                "professional": "work",
                "family": "personal",
                "friends": "personal",
                "marketing": "promotion",
                "advertisement": "promotion",
                "urgent": "important",
                "critical": "important"
            }
            normalized["category"] = category_map.get(category, "other")
        
        # Validate urgency (1-5)
        try:
            urgency = int(result.get("urgency", 3))
            if 1 <= urgency <= 5:
                normalized["urgency"] = urgency
            else:
                normalized["urgency"] = max(1, min(5, urgency))  # Clamp to 1-5
        except (ValueError, TypeError):
            normalized["urgency"] = 3
        
        # Get suggested reply
        suggested_reply = result.get("suggested_reply", "")
        if suggested_reply:
            normalized["suggested_reply"] = suggested_reply.strip()
        
        # Get summary
        summary = result.get("summary", "")
        if summary:
            normalized["summary"] = summary.strip()
        
        return normalized
    
    def generate_reply_only(self, email_data: Dict[str, Any]) -> str:
        """
        Generate only a reply for an email (simpler, faster).
        
        Args:
            email_data: Dictionary with email information
            
        Returns:
            Generated reply text or empty string on failure
        """
        subject = email_data.get('subject', '(No Subject)')
        body = email_data.get('body', '')
        
        # Truncate if needed
        max_body_length = 1000
        if len(body) > max_body_length:
            body = body[:max_body_length] + "..."
        
        prompt = f"""Write a professional, concise reply to this email.

Subject: {subject}
Content: {body}

Reply:"""
        
        response = self._call_ollama(prompt)
        if response:
            # Clean up the response
            response = response.strip()
            # Remove any markdown formatting if present
            if response.startswith('```'):
                lines = response.split('\n')
                if len(lines) > 2:
                    response = '\n'.join(lines[1:-1]).strip()
            
            return response
        
        return ""
    
    def batch_process_emails(self, emails: list) -> list:
        """
        Process multiple emails in sequence.
        
        Args:
            emails: List of email dictionaries
            
        Returns:
            List of processed results
        """
        results = []
        
        for i, email in enumerate(emails):
            logger.info(f"Processing email {i + 1}/{len(emails)}")
            result = self.process_email(email)
            results.append(result)
            
            # Small delay to avoid overwhelming the server
            if i < len(emails) - 1:
                time.sleep(0.5)
        
        return results
    
    def __del__(self):
        """Cleanup session on destruction."""
        if hasattr(self, 'session'):
            self.session.close()


# Factory function
def create_email_processor(
    ollama_host: str = "http://localhost:11434",
    model: str = "llama3"
) -> Optional[OllamaEmailProcessor]:
    """
    Create and initialize an email processor.
    
    Args:
        ollama_host: Ollama server URL
        model: Model name
        
    Returns:
        Initialized processor or None if connection fails
    """
    try:
        processor = OllamaEmailProcessor(ollama_host, model)
        return processor
    except Exception as e:
        logger.error(f"Failed to create email processor: {e}")
        return None


# Example usage and test function
def test_ollama_processor():
    """Test the Ollama email processor."""
    print("Testing Ollama Email Processor")
    print("=" * 50)
    
    # Create processor
    processor = create_email_processor()
    
    if not processor:
        print("Failed to initialize Ollama processor.")
        print("Make sure Ollama is running: 'ollama serve'")
        print("And the model is available: 'ollama pull llama3'")
        return
    
    print("✓ Ollama processor initialized successfully")
    
    # Test with a sample email
    sample_email = {
        "subject": "Meeting Rescheduled",
        "sender": "John Doe <john@example.com>",
        "sender_address": "john@example.com",
        "body": """Hi Team,

Due to unforeseen circumstances, we need to reschedule our weekly team meeting 
from tomorrow at 10 AM to Thursday at 2 PM.

Please let me know if this time works for everyone. The agenda remains the same.

Best regards,
John"""
    }
    
    print(f"\nProcessing sample email: {sample_email['subject']}")
    
    try:
        result = processor.process_email(sample_email)
        
        if result.get("processing_success"):
            print("\n✓ Email processed successfully!")
            print(f"Category: {result['category']}")
            print(f"Urgency: {result['urgency']}/5")
            print(f"Summary: {result.get('summary', 'N/A')}")
            print(f"\nSuggested Reply:\n{result['suggested_reply']}")
        else:
            print(f"\n✗ Processing failed: {result.get('error_message', 'Unknown error')}")
            
    except Exception as e:
        print(f"\n✗ Error during processing: {e}")


if __name__ == "__main__":
    test_ollama_processor()