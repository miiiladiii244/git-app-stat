#!/bin/bash

# Change to the script's directory
cd "$(dirname "$0")"

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed or not in your PATH."
    echo "Please install Python 3."
    exit 1
fi

# Display Python version
echo "Found $(python3 --version)"

# Check for Pip
if ! python3 -m pip --version &> /dev/null; then
    echo "Error: pip is not installed."
    echo "Please ensure pip is installed with your Python distribution."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Starting App..."
streamlit run app.py
