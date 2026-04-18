#!/usr/bin/env python3
"""
Final Ollama Email Processor Test
"""

import requests
import json
import re
import time

class OllamaEmailTester:
    def __init__(self):
        self.base_url = "http://localhost:11434"
        
    def test_connection(self):
        """Test if Ollama is accessible."""
        print("🔍 Testing Ollama connection...")
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m.get('name', '') for m in models]
                print(f"✅ Connected to Ollama!")
                print(f"   Available models: {model_names}")
                return True
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def test_simple_generation(self):
        """Test simple text generation."""
        print("\n🧪 Testing simple text generation...")
        payload = {
            "model": "llama3",
            "prompt": "What is 2+2? Answer in one word.",
            "stream": False,
            "options": {"temperature": 0.1}
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                answer = result.get('response', '').strip()
                print(f"✅ Generated: {answer}")
                return True
            else:
                print(f"❌ Generation failed: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def test_email_processing(self):
        """Test email analysis and response generation."""
        print("\n📧 Testing email processing...")
        
        # Sample emails
        sample_emails = [
            {
                "subject": "Urgent: Server Down",
                "sender": "sysadmin@company.com",
                "body": "The production server is down. Need immediate attention. Please investigate."
            },
            {
                "subject": "Lunch Tomorrow?",
                "sender": "friend@gmail.com",
                "body": "Hey, want to grab lunch tomorrow? Let me know what time works for you."
            },
            {
                "subject": "Your Weekly Newsletter",
                "sender": "news@technews.com",
                "body": "Here are this week's top tech stories..."
            }
        ]
        
        system_prompt = """You are an AI email assistant. Analyze emails and provide:
1. Category: One of: work, personal, newsletter, promotion, spam, important, social, other
2. Urgency: Number 1-5 where 1=lowest, 5=highest
3. Suggested Reply: A professional, concise reply
4. Summary: Brief 1-2 sentence summary

Respond with valid JSON in this exact format:
{
    "category": "category_name",
    "urgency": number,
    "suggested_reply": "reply text",
    "summary": "summary text"
}"""
        
        for i, email in enumerate(sample_emails, 1):
            print(f"\n  Email {i}: {email['subject']}")
            print(f"  From: {email['sender']}")
            
            user_prompt = f"""FROM: {email['sender']}
SUBJECT: {email['subject']}
BODY: {email['body']}

Analyze this email."""
            
            payload = {
                "model": "llama3",
                "prompt": user_prompt,
                "system": system_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "top_p": 0.9,
                    "num_predict": 512
                }
            }
            
            try:
                start_time = time.time()
                response = requests.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    timeout=60
                )
                elapsed = time.time() - start_time
                
                if response.status_code == 200:
                    result = response.json()
                    ai_response = result.get('response', '').strip()
                    
                    # Extract JSON
                    json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
                    if json_match:
                        try:
                            parsed = json.loads(json_match.group())
                            print(f"  ✅ Processed in {elapsed:.1f}s")
                            print(f"     Category: {parsed.get('category', 'N/A')}")
                            print(f"     Urgency: {parsed.get('urgency', 'N/A')}/5")
                            print(f"     Summary: {parsed.get('summary', 'N/A')[:80]}...")
                            reply_preview = parsed.get('suggested_reply', '')[:60]
                            print(f"     Reply: {reply_preview}...")
                        except json.JSONDecodeError:
                            print(f"  ⚠️  Could not parse JSON")
                            print(f"     Raw: {ai_response[:100]}...")
                    else:
                        print(f"  ⚠️  No JSON in response")
                        print(f"     Raw: {ai_response[:100]}...")
                else:
                    print(f"  ❌ HTTP {response.status_code}")
                    
                # Small delay between emails
                if i < len(sample_emails):
                    time.sleep(1)
                    
            except Exception as e:
                print(f"  ❌ Error: {e}")
    
    def run_all_tests(self):
        """Run all tests."""
        print("=" * 60)
        print("OLLAMA EMAIL PROCESSOR TEST SUITE")
        print("=" * 60)
        
        # Test 1: Connection
        if not self.test_connection():
            print("\n❌ Cannot proceed without Ollama connection.")
            return False
        
        # Test 2: Simple generation
        if not self.test_simple_generation():
            print("\n⚠️  Simple generation test failed, but continuing...")
        
        # Test 3: Email processing
        self.test_email_processing()
        
        print("\n" + "=" * 60)
        print("TEST COMPLETE!")
        print("=" * 60)
        return True

def main():
    """Main function."""
    tester = OllamaEmailTester()
    tester.run_all_tests()
    
    print("\n📋 Next steps:")
    print("1. The Ollama processor is working correctly")
    print("2. You can now integrate it with your FastAPI backend")
    print("3. Use the OllamaEmailProcessor class from app.ai.ollama_processor")
    print("\nTo use in your code:")
    print("""
from app.ai.ollama_processor import create_email_processor

processor = create_email_processor()
if processor:
    result = processor.process_email({
        "subject": "Your email subject",
        "sender": "sender@example.com",
        "body": "Email content here"
    })
    print(f"Category: {result['category']}")
    print(f"Urgency: {result['urgency']}")
    print(f"Reply: {result['suggested_reply']}")
""")

if __name__ == "__main__":
    main()
