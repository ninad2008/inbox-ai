#!/usr/bin/env python3
"""
Simple SMTP test without dotenv
"""

import sys
sys.path.append('.')

# Test using direct credentials
EMAIL_ADDRESS = "smupanna@gmail.com"  # Your email
EMAIL_PASSWORD = "euhengpvbjrgyicn"   # Your App Password

from app.email.smtp_client import create_smtp_client

print("Testing Gmail SMTP Client")
print("=" * 50)
print(f"Testing with: {EMAIL_ADDRESS}")

try:
    with create_smtp_client(EMAIL_ADDRESS, EMAIL_PASSWORD) as client:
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
                to_email=EMAIL_ADDRESS,
                subject="Sample Reply from AI Inbox",
                body="This is a sample reply sent via the AI Inbox SMTP client."
            )
            
            if sample_success:
                print("✅ Sample reply sent successfully")
            else:
                print("❌ Failed to send sample reply")
        else:
            print("❌ Failed to create SMTP client")
            
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nTroubleshooting tips:")
    print("1. Make sure you're using an App Password, not your regular password")
    print("2. Enable 2-factor authentication")
    print("3. Generate App Password for 'Mail'")
    print("4. Check if SMTP is enabled in Gmail settings")
