#!/bin/bash

echo "Stopping Pharmaceutical Sales Analysis System..."

# Kill Node.js processes
pkill -f "node.*mcp-bridge-pharma"
pkill -f "node.*server-pharma"
pkill -f "node.*sort-mcp-server"
pkill -f "node.*multiply-mcp-server"

# Kill Python MCP server
pkill -f "python.*mcp_real.py"

echo "All services stopped."