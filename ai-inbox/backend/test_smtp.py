#!/usr/bin/env python3
"""
Test script for SMTP client
"""

import sys
sys.path.append('.')

from app.email.smtp_client import test_smtp_client

if __name__ == "__main__":
    test_smtp_client()
