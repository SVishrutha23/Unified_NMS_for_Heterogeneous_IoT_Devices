#!/bin/bash

echo "Starting NMS System without Docker..."
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed. Please install Python 3.8+"
    exit 1
fi

# Install required packages
echo "Installing required packages..."
pip3 install -r requirements_simple.txt

# Start the NMS simulator
echo "Starting NMS Simulator..."
python3 run_without_docker.py

