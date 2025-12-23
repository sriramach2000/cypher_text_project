#!/bin/bash
# Entrypoint script for RSA Cryptosystem container
# Runs the combined server (HTML + semantic analysis on port 80)

set -e

echo "Starting RSA Cryptosystem..."
echo "Server will be available on port 80"

# Run the combined server
exec python combined_server.py
