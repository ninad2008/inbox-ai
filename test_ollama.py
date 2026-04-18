#!/usr/bin/env python3
"""
Test script for Ollama email processor
"""

import sys
sys.path.append('.')

from app.ai.ollama_processor import test_ollama_processor

if __name__ == "__main__":
    test_ollama_processor()
