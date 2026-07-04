#!/bin/bash

# Define the path to the shutdown trigger file
SHUTDOWN_FILE="/tmp/shutdown_trigger"

# Function to handle shutdown
shutdown() {
    echo "SIGTERM received, creating shutdown trigger file..."
    # Create the shutdown trigger file
    touch "$SHUTDOWN_FILE"
    # Give the server some time to shut down gracefully
    sleep 5
    exit 0
}

# Trap the SIGTERM signal and call the shutdown function
trap shutdown SIGTERM

# Start the Unity server in the background
./NT_GroundedServer.x86_64 &

# Wait for the server process to finish
wait $!