
"""
IMAP Gmail Client Module
Handles Gmail connection and email fetching using imapclient and pyzmail
"""

import ssl
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

from imapclient import IMAPClient
import pyzmail

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GmailIMAPClient:
    """Client for connecting to Gmail via IMAP and fetching emails."""
    
    def __init__(
        self,
        email_address: str,
        password: str,
        imap_server: str = "imap.gmail.com",
        imap_port: int = 993,
        use_ssl: bool = True
    ):
        """
        Initialize Gmail IMAP client.
        
        Args:
            email_address: Gmail email address
            password: App password or account password
            imap_server: IMAP server address
            imap_port: IMAP server port
            use_ssl: Whether to use SSL/TLS
        """
        self.email_address = email_address
        self.password = password
        self.imap_server = imap_server
        self.imap_port = imap_port
        self.use_ssl = use_ssl
        self.client: Optional[IMAPClient] = None
        
    def connect(self) -> bool:
        """
        Connect to Gmail IMAP server.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            logger.info(f"Connecting to {self.imap_server}:{self.imap_port}")
            
            # Create SSL context for secure connection
            ssl_context = ssl.create_default_context()
            
            # Connect to IMAP server
            self.client = IMAPClient(
                host=self.imap_server,
                port=self.imap_port,
                ssl=self.use_ssl,
                ssl_context=ssl_context
            )
            
            # Login
            self.client.login(self.email_address, self.password)
            
            # Select INBOX folder
            self.client.select_folder('INBOX', readonly=True)
            
            logger.info(f"Successfully connected as {self.email_address}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Gmail: {e}")
            self.client = None
            return False
    
    def disconnect(self) -> None:
        """Disconnect from IMAP server."""
        if self.client:
            try:
                self.client.logout()
                logger.info("Disconnected from Gmail")
            except Exception as e:
                logger.error(f"Error during logout: {e}")
            finally:
                self.client = None
    
    def fetch_unread_emails(self, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Fetch unread emails from INBOX.
        
        Args:
            limit: Maximum number of emails to fetch
            
        Returns:
            List of email dictionaries with extracted data
        """
        if not self.client:
            logger.error("Not connected to Gmail. Call connect() first.")
            return []
        
        emails = []
        
        try:
            # Search for unread emails
            messages = self.client.search(['UNSEEN'])
            
            if not messages:
                logger.info("No unread emails found")
                return []
            
            logger.info(f"Found {len(messages)} unread emails")
            
            # Limit the number of emails to fetch
            messages_to_fetch = messages[-limit:]  # Get most recent emails
            
            # Fetch email data
            raw_messages = self.client.fetch(messages_to_fetch, ['RFC822', 'INTERNALDATE'])
            
            for msg_id, data in raw_messages.items():
                try:
                    email_data = self._parse_email(msg_id, data)
                    if email_data:
                        emails.append(email_data)
                        
                        # Mark as read (optional - uncomment if needed)
                        # self.client.add_flags(msg_id, [b'\\Seen'])
                        
                except Exception as e:
                    logger.error(f"Error parsing email {msg_id}: {e}")
                    continue
            
            logger.info(f"Successfully parsed {len(emails)} emails")
            
        except Exception as e:
            logger.error(f"Error fetching emails: {e}")
        
        return emails
    
    def _parse_email(self, msg_id: int, data: dict) -> Optional[Dict[str, Any]]:
        """
        Parse raw email data into structured format.
        
        Args:
            msg_id: Email message ID
            data: Raw email data from IMAP
            
        Returns:
            Dictionary with parsed email data or None if parsing fails
        """
        try:
            # Extract RFC822 message
            if b'RFC822' not in data:
                logger.warning(f"No RFC822 data for message {msg_id}")
                return None
            
            raw_message = data[b'RFC822']
            
            # Parse with pyzmail
            message = pyzmail.PyzMessage.factory(raw_message)
            
            # Extract sender information
            sender_name, sender_address = message.get_address('from')
            sender = sender_address or sender_name or "Unknown"
            
            # Extract recipients
            to_addresses = message.get_addresses('to') or []
            cc_addresses = message.get_addresses('cc') or []
            bcc_addresses = message.get_addresses('bcc') or []
            
            # Extract subject
            subject = message.get_subject() or "(No Subject)"
            
            # Extract body (prefer text over HTML)
            body = ""
            if message.text_part:
                body = message.text_part.get_payload().decode(
                    message.text_part.charset or 'utf-8', 
                    errors='replace'
                )
            elif message.html_part:
                # Basic HTML to text conversion
                import html
                html_content = message.html_part.get_payload().decode(
                    message.html_part.charset or 'utf-8',
                    errors='replace'
                )
                # Simple HTML stripping
                body = html.unescape(html_content)
                # Remove HTML tags (basic)
                import re
                body = re.sub(r'<[^>]+>', '', body)
            
            # Extract date
            date_received = None
            if b'INTERNALDATE' in data:
                date_received = data[b'INTERNALDATE']
            
            # Extract message ID from headers
            message_id = message.get_decoded_header('message-id', '')
            
            # Build email dictionary
            email_dict = {
                'id': msg_id,
                'message_id': message_id,
                'subject': subject,
                'sender': sender,
                'sender_name': sender_name,
                'sender_address': sender_address,
                'to': [addr[1] for addr in to_addresses],
                'cc': [addr[1] for addr in cc_addresses],
                'bcc': [addr[1] for addr in bcc_addresses],
                'body': body.strip(),
                'date_received': date_received,
                'is_text': message.text_part is not None,
                'is_html': message.html_part is not None,
                'has_attachments': len(message.mailparts) > 1,
                'size_bytes': len(raw_message)
            }
            
            return email_dict
            
        except Exception as e:
            logger.error(f"Failed to parse email {msg_id}: {e}")
            return None
    
    def fetch_recent_emails(self, days: int = 7, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Fetch recent emails from the last N days.
        
        Args:
            days: Number of days to look back
            limit: Maximum number of emails to fetch
            
        Returns:
            List of email dictionaries
        """
        if not self.client:
            logger.error("Not connected to Gmail. Call connect() first.")
            return []
        
        try:
            # Calculate date threshold
            since_date = (datetime.now() - timedelta(days=days)).strftime('%d-%b-%Y')
            
            # Search for recent emails
            messages = self.client.search(['SINCE', since_date])
            
            if not messages:
                logger.info(f"No emails found since {since_date}")
                return []
            
            # Get most recent emails
            messages_to_fetch = messages[-limit:]
            
            # Fetch and parse emails
            raw_messages = self.client.fetch(messages_to_fetch, ['RFC822', 'INTERNALDATE'])
            
            emails = []
            for msg_id, data in raw_messages.items():
                email_data = self._parse_email(msg_id, data)
                if email_data:
                    emails.append(email_data)
            
            return emails
            
        except Exception as e:
            logger.error(f"Error fetching recent emails: {e}")
            return []
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()


def create_gmail_client(
    email_address: str,
    password: str,
    imap_server: str = "imap.gmail.com",
    imap_port: int = 993
) -> GmailIMAPClient:
    """
    Factory function to create and connect Gmail client.
    
    Args:
        email_address: Gmail email address
        password: App password
        imap_server: IMAP server
        imap_port: IMAP port
        
    Returns:
        Connected GmailIMAPClient instance
    """
    client = GmailIMAPClient(
        email_address=email_address,
        password=password,
        imap_server=imap_server,
        imap_port=imap_port
    )
    
    if client.connect():
        return client
    else:
        raise ConnectionError(f"Failed to connect to Gmail as {email_address}")


# Example usage function
def example_fetch_unread_emails():
    """Example function showing how to use the Gmail client."""
    import os
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    email_address = os.getenv('EMAIL_ADDRESS')
    password = os.getenv('EMAIL_PASSWORD')
    
    if not email_address or not password:
        logger.error("Please set EMAIL_ADDRESS and EMAIL_PASSWORD in .env file")
        return
    
    # Using context manager (recommended)
    try:
        with create_gmail_client(email_address, password) as client:
            # Fetch unread emails
            emails = client.fetch_unread_emails(limit=5)
            
            if emails:
                print(f"\nFound {len(emails)} unread emails:")
                for i, email in enumerate(emails, 1):
                    print(f"\n--- Email {i} ---")
                    print(f"Subject: {email['subject']}")
                    print(f"From: {email['sender']}")
                    print(f"Date: {email['date_received']}")
                    print(f"Body preview: {email['body'][:200]}...")
            else:
                print("No unread emails found")
                
    except Exception as e:
        logger.error(f"Error in example: {e}")


if __name__ == "__main__":
    # Run example if script is executed directly
    example_fetch_unread_emails()
