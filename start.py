#!/usr/bin/env python3
"""
Startup script for Stock Risk Monitor
Starts both the FastAPI backend and Streamlit frontend
"""

import subprocess
import sys
import time
import os
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    try:
        import fastapi
        import streamlit
        import pandas
        import numpy
        import yfinance
        import plotly
        import vaderSentiment
        print("SUCCESS: Core dependencies are installed")
        return True
    except ImportError as e:
        print(f"ERROR: Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def start_backend():
    """Start the FastAPI backend"""
    print("Starting FastAPI backend...")
    backend_process = subprocess.Popen([
        sys.executable, "-m", "uvicorn", 
        "app.main:app", 
        "--host", "0.0.0.0", 
        "--port", "8000",
        "--reload"
    ])
    return backend_process

def start_frontend():
    """Start the Streamlit frontend"""
    print("Starting Streamlit frontend...")
    # Wait a bit for backend to start
    time.sleep(3)
    
    frontend_process = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", 
        "ui/app.py", 
        "--server.port", "8501",
        "--server.address", "0.0.0.0"
    ])
    return frontend_process

def main():
    """Main startup function"""
    print("Stock Risk Monitor - Starting up...")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check if we're in the right directory
    if not Path("app").exists() or not Path("ui").exists():
        print("ERROR: Please run this script from the project root directory")
        sys.exit(1)
    
    try:
        # Start backend
        backend_process = start_backend()
        
        # Start frontend
        frontend_process = start_frontend()
        
        print("\n" + "=" * 50)
        print("SUCCESS: Stock Risk Monitor is running!")
        print("Frontend: http://localhost:8501")
        print("API: http://localhost:8000")
        print("API Docs: http://localhost:8000/docs")
        print("\nPress Ctrl+C to stop both services")
        print("=" * 50)
        
        # Wait for processes
        try:
            backend_process.wait()
        except KeyboardInterrupt:
            print("\nShutting down...")
            backend_process.terminate()
            frontend_process.terminate()
            print("Shutdown complete")
            
    except Exception as e:
        print(f"ERROR: Error starting services: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
