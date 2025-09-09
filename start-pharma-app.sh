#!/bin/bash

echo "================================"
echo "Starting Pharmaceutical Sales Analysis System"
echo "================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    echo "Please install Python 3 and try again"
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo -e "${RED}Error: Node.js is not installed${NC}"
    echo "Please install Node.js and try again"
    exit 1
fi

# Check if required Python packages are installed
echo -e "${YELLOW}Checking Python dependencies...${NC}"
python3 -c "import pandas, xgboost, optuna, shap" 2> /dev/null
if [ $? -ne 0 ]; then
    echo -e "${YELLOW}Installing Python dependencies...${NC}"
    pip3 install -r pharma_drivers_mcp/requirements.txt
fi

# Check if Node modules are installed
if [ ! -d "gemini-chat-app/node_modules" ]; then
    echo -e "${YELLOW}Installing Node.js dependencies...${NC}"
    cd gemini-chat-app
    npm install
    cd ..
fi

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}Shutting down services...${NC}"
    kill $BRIDGE_PID 2>/dev/null
    kill $SERVER_PID 2>/dev/null
    echo -e "${GREEN}All services stopped${NC}"
    exit 0
}

trap cleanup INT TERM

# Start MCP Bridge in background
echo -e "${GREEN}Starting MCP Bridge with Pharma support...${NC}"
cd gemini-chat-app
node mcp-bridge-pharma.js &
BRIDGE_PID=$!
cd ..

# Wait for bridge to initialize
sleep 3

# Start Gemini server in background
echo -e "${GREEN}Starting Gemini Chat Server...${NC}"
cd gemini-chat-app
node server-pharma.js &
SERVER_PID=$!
cd ..

# Wait for server to start
sleep 2

echo -e "${GREEN}================================${NC}"
echo -e "${GREEN}System Started Successfully!${NC}"
echo -e "${GREEN}================================${NC}"
echo ""
echo "Access the application at:"
echo -e "${YELLOW}http://localhost:3000/pharma.html${NC}"
echo ""
echo "Available features:"
echo "  - Upload HCP sales CSV data"
echo "  - Train XGBoost model"
echo "  - Optimize hyperparameters with Optuna"
echo "  - Generate SHAP-based drivers analysis"
echo "  - Create executive reports"
echo "  - Chat with Gemini about results"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Keep script running
wait $SERVER_PID