#!/bin/bash
echo "===================================="
echo "AI Trading System - Quick Setup"
echo "===================================="
echo

echo "Step 1: Installing Python packages..."
pip install -r requirements.txt

echo
echo "Step 2: Creating environment file..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file from template"
else
    echo ".env file already exists"
fi

echo
echo "Step 3: Setup complete!"
echo
echo "To run the system:"
echo "  python main.py"
echo
echo "To configure API keys:"
echo "  Edit the .env file and add your keys"
echo
echo "Dashboard will be available at: http://localhost:8501"
echo "API will be available at: http://localhost:8000"
echo
