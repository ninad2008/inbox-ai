"""
Simple configuration without pydantic-settings
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Settings:
    def __init__(self):
        # Email Configuration
        self.email_address = os.getenv('EMAIL_ADDRESS', '')
        self.email_password = os.getenv('EMAIL_PASSWORD', '')
        self.imap_server = os.getenv('IMAP_SERVER', 'imap.gmail.com')
        self.imap_port = int(os.getenv('IMAP_PORT', '993'))
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        
        # Ollama Configuration
        self.ollama_host = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
        self.ollama_model = os.getenv('OLLAMA_MODEL', 'llama3:latest')
        
        # Database
        self.database_url = os.getenv('DATABASE_URL', 'sqlite:///./ai_inbox.db')
        
        # Application
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.max_emails_per_fetch = int(os.getenv('MAX_EMAILS_PER_FETCH', '50'))
        self.ai_response_enabled = os.getenv('AI_RESPONSE_ENABLED', 'true').lower() == 'true'

settings = Settings()
