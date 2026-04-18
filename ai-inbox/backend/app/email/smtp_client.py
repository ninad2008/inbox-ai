"""
SMTP Email Sender Module
Handles sending emails via Gmail SMTP
"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional, Union
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class GmailSMTPClient:
    """Client for sending emails via Gmail SMTP."""
    
    def __init__(
        self,
        email_address: str,
        password: str,
        smtp_server: str = "smtp.gmail.com",
        smtp_port: int = 587,
        use_tls: bool = True
    ):
        """
        Initialize Gmail SMTP client.
        
        Args:
            email_address: Gmail email address
            password: App password or account password
            smtp_server: SMTP server address
            smtp_port: SMTP server port
            use_tls: Whether to use TLS encryption
        """
        self.email_address = email_address
        self.password = password
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.use_tls = use_tls
        self.server: Optional[smtplib.SMTP] = None
        
    def connect(self) -> bool:
        """
        Connect to Gmail SMTP server.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            logger.info(f"Connecting to {self.smtp_server}:{self.smtp_port}")
            
            # Create SMTP connection
            self.server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            self.server.ehlo()  # Identify ourselves to the SMTP server
            
            if self.use_tls:
                # Start TLS encryption
                context = ssl.create_default_context()
                self.server.starttls(context=context)
                self.server.ehlo()  # Re-identify ourselves after TLS
            
            # Login
            self.server.login(self.email_address, self.password)
            
            logger.info(f"Successfully connected as {self.email_address}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to SMTP server: {e}")
            self.server = None
            return False
    
    def disconnect(self) -> None:
        """Disconnect from SMTP server."""
        if self.server:
            try:
                self.server.quit()
                logger.info("Disconnected from SMTP server")
            except Exception as e:
                logger.error(f"Error during disconnect: {e}")
            finally:
                self.server = None
    
    def send_reply(
        self,
        to_email: Union[str, List[str]],
        subject: str,
        body: str,
        cc: Optional[Union[str, List[str]]] = None,
        bcc: Optional[Union[str, List[str]]] = None,
        html_body: Optional[str] = None,
        reply_to: Optional[str] = None
    ) -> bool:
        """
        Send an email reply.
        
        Args:
            to_email: Recipient email address(es)
            subject: Email subject
            body: Plain text email body
            cc: CC recipient(s) (optional)
            bcc: BCC recipient(s) (optional)
            html_body: HTML email body (optional)
            reply_to: Reply-To address (optional)
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self.server:
            logger.error("Not connected to SMTP server. Call connect() first.")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.email_address
            msg['Subject'] = subject
            msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')
            
            # Handle recipients
            if isinstance(to_email, list):
                msg['To'] = ', '.join(to_email)
            else:
                msg['To'] = to_email
            
            # Add CC if provided
            if cc:
                if isinstance(cc, list):
                    msg['Cc'] = ', '.join(cc)
                else:
                    msg['Cc'] = cc
            
            # Add Reply-To if provided
            if reply_to:
                msg['Reply-To'] = reply_to
            
            # Create recipients list for sending
            recipients = []
            if isinstance(to_email, list):
                recipients.extend(to_email)
            else:
                recipients.append(to_email)
            
            if cc:
                if isinstance(cc, list):
                    recipients.extend(cc)
                else:
                    recipients.append(cc)
            
            if bcc:
                if isinstance(bcc, list):
                    recipients.extend(bcc)
                else:
                    recipients.append(bcc)
            
            # Add plain text body
            msg.attach(MIMEText(body, 'plain'))
            
            # Add HTML body if provided
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))
            
            # Send email
            self.server.sendmail(
                self.email_address,
                recipients,
                msg.as_string()
            )
            
            logger.info(f"Email sent successfully to {', '.join(recipients)}")
            logger.debug(f"Subject: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def send_email(
        self,
        to_email: Union[str, List[str]],
        subject: str,
        body: str,
        **kwargs
    ) -> bool:
        """
        Alias for send_reply for backward compatibility.
        """
        return self.send_reply(to_email, subject, body, **kwargs)
    
    def send_ai_generated_reply(
        self,
        original_email: dict,
        ai_suggested_reply: str,
        customize: bool = True
    ) -> bool:
        """
        Send an AI-generated reply to an email.
        
        Args:
            original_email: Dictionary with original email data
            ai_suggested_reply: AI-generated reply text
            customize: Whether to customize subject with "Re:"
            
        Returns:
            bool: True if email sent successfully
        """
        # Extract original email info
        original_sender = original_email.get('sender_address') or original_email.get('sender')
        original_subject = original_email.get('subject', '')
        
        # Prepare reply
        to_email = original_sender
        subject = f"Re: {original_subject}" if customize and original_subject else "Reply"
        body = ai_suggested_reply
        
        # Add context to the reply
        if customize:
            body = f"{body}\n\n--\nSent via AI Inbox"
        
        return self.send_reply(to_email, subject, body)
    
    def test_connection(self) -> bool:
        """
        Test SMTP connection by sending a test email to yourself.
        
        Returns:
            bool: True if test successful
        """
        test_subject = "AI Inbox - SMTP Test"
        test_body = f"""This is a test email from AI Inbox SMTP Client.

Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

If you received this email, your SMTP configuration is working correctly.

Best regards,
AI Inbox System"""

        try:
            success = self.send_reply(
                to_email=self.email_address,
                subject=test_subject,
                body=test_body
            )
            
            if success:
                logger.info("✅ SMTP test email sent successfully")
            else:
                logger.error("❌ Failed to send test email")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ SMTP test failed: {e}")
            return False
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()


def create_smtp_client(
    email_address: str,
    password: str,
    smtp_server: str = "smtp.gmail.com",
    smtp_port: int = 587
) -> Optional[GmailSMTPClient]:
    """
    Factory function to create and connect SMTP client.
    
    Args:
        email_address: Gmail email address
        password: App password
        smtp_server: SMTP server
        smtp_port: SMTP port
        
    Returns:
        Connected GmailSMTPClient instance or None if connection fails
    """
    client = GmailSMTPClient(
        email_address=email_address,
        password=password,
        smtp_server=smtp_server,
        smtp_port=smtp_port
    )
    
    if client.connect():
        return client
    else:
        logger.error(f"Failed to connect to SMTP as {email_address}")
        return None


# Example usage and test function
def test_smtp_client():
    """Test the SMTP client."""
    import os
    from dotenv import load_dotenv
    
    print("Testing Gmail SMTP Client")
    print("=" * 50)
    
    # Load environment variables
    load_dotenv()
    
    email_address = os.getenv('EMAIL_ADDRESS')
    password = os.getenv('EMAIL_PASSWORD')
    
    if not email_address or not password:
        print("❌ Please set EMAIL_ADDRESS and EMAIL_PASSWORD in .env file")
        return
    
    print(f"Testing with: {email_address}")
    
    # Using context manager (recommended)
    try:
        with create_smtp_client(email_address, password) as client:
            if client:
                print("✅ Connected to Gmail SMTP")
                
                # Test sending email to yourself
                print("\nSending test email...")
                success = client.test_connection()
                
                if success:
                    print("✅ Test email sent! Check your inbox.")
                else:
                    print("❌ Failed to send test email")
                    
                # Example: Send a reply
                print("\nExample: Sending a sample reply...")
                sample_success = client.send_reply(
                    to_email=email_address,
                    subject="Sample Reply from AI Inbox",
                    body="This is a sample reply sent via the AI Inbox SMTP client."
                )
                
                if sample_success:
                    print("✅ Sample reply sent successfully")
                else:
                    print("❌ Failed to send sample reply")
                    
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nTroubleshooting tips:")
        print("1. Make sure you're using an App Password, not your regular password")
        print("2. Enable 2-factor authentication")
        print("3. Generate App Password for 'Mail'")
        print("4. Check if SMTP is enabled in Gmail settings")


# FastAPI integration helper
def get_smtp_client_from_settings():
    """
    Create SMTP client using settings from config.
    For use in FastAPI applications.
    """
    from app.config import settings
    
    return create_smtp_client(
        email_address=settings.email_address,
        password=settings.email_password,
        smtp_server=settings.smtp_server,
        smtp_port=settings.smtp_port
    )


if __name__ == "__main__":
    test_smtp_client()