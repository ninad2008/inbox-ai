"""
Configuration management for AI Inbox
"""

from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Email Configuration
    email_address: str = "smupanna@gmail.com"
    email_password: str = "euhengpvbjrgyicn"
    imap_server: str = "imap.gmail.com"
    imap_port: int = 993
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    
    
    # Ollama Configuration
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3"
    
    # Database
    database_url: str = "sqlite:///./ai_inbox.db"
    
    # Application Settings
    log_level: str = "INFO"
    max_emails_per_fetch: int = 50
    ai_response_enabled: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Create settings instance
settings = Settings()