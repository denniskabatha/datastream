#!/usr/bin/env python3
"""
KABATHA Market Dashboard - Easy Setup & Run Script

Simply run: python3 run.py

This will start the futuristic market data dashboard on http://localhost:5000
"""

import os
import sys
import subprocess

def main():
    print("🚀 Starting KABATHA Market Dashboard...")
    print("💫 Futuristic Real-Time Market Data System")
    print("-" * 50)
    
    # Check if we're in Replit environment
    if os.environ.get('REPLIT_DB_URL'):
        print("📡 Running on Replit - Starting with gunicorn...")
        os.system("gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app")
    else:
        print("💻 Running locally - Starting Flask development server...")
        # For local development
        os.environ.setdefault('SESSION_SECRET', 'dev-secret-key-change-in-production')
        os.environ.setdefault('DATABASE_URL', 'sqlite:///market_data.db')
        
        from main import app
        app.run(host='0.0.0.0', port=5000, debug=True)

if __name__ == "__main__":
    main()