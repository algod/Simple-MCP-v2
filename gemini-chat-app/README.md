# Gemini CSV Sorter with MCP Integration

A web application that combines Gemini 2.5 Pro's AI capabilities with an MCP (Model Context Protocol) server to sort CSV files containing numbers.

## Features

- 🤖 **Gemini 2.5 Pro Integration**: Natural language processing and intelligent function calling
- 🔧 **MCP Server Integration**: Leverages your existing sort-mcp-server for CSV processing
- 📁 **File Upload**: Drag-and-drop or click to upload CSV files
- 💬 **Chat Interface**: Interactive chat UI for communicating with Gemini
- 📥 **Download Results**: Sorted CSV files available for immediate download
- 🔌 **WebSocket Bridge**: Real-time communication between Gemini and MCP server

## Architecture

```
User → Web UI → Express Server → Gemini API → MCP Bridge → MCP Server
         ↑                           ↓              ↓           ↓
         └─────── Sorted CSV ←──────┴──────────────┴───────────┘
```

## Prerequisites

- Node.js 18+ installed
- Gemini API key (get it from [Google AI Studio](https://aistudio.google.com/app/apikey))
- The MCP server already built (from sort-mcp-server directory)

## Installation

1. **Navigate to the app directory:**
```bash
cd "/Users/kumarayush/Projects/Simple MCP/gemini-chat-app"
```

2. **Install dependencies:**
```bash
npm install
```

3. **Set up environment variables:**
```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:
```
GEMINI_API_KEY=your_actual_gemini_api_key_here
PORT=3000
MCP_BRIDGE_PORT=8080
```

## Running the Application

You need to run three components:

### 1. Start the MCP Bridge (Terminal 1):
```bash
npm run bridge
```
This starts the WebSocket bridge on port 8080 that connects to your MCP server.

### 2. Start the Express Server (Terminal 2):
```bash
npm start
```
This starts the main web server on port 3000.

### 3. Open the Application:
Open your browser and navigate to:
```
http://localhost:3000
```

## Usage

1. **Upload a CSV File:**
   - Click the upload area or drag-and-drop a CSV file
   - The CSV should contain numbers in the first column

2. **Interact with Gemini:**
   - Type a message like "Sort my numbers" or "Please sort the CSV file"
   - Or just upload the file and click send without a message

3. **Download Results:**
   - Once processed, a download button will appear
   - Click to download the sorted CSV file

## How It Works

1. **User uploads CSV** through the web interface
2. **Express server** receives the file and sends it to Gemini API
3. **Gemini 2.5 Pro** analyzes the request and decides to call the sort function
4. **Function call** triggers the MCP Bridge via WebSocket
5. **MCP Bridge** communicates with your MCP server (sort-mcp-server)
6. **MCP server** sorts the numbers and saves to a new file
7. **Results** flow back through the chain to the user
8. **User downloads** the sorted CSV file

## Project Structure

```
gemini-chat-app/
├── server.js           # Express server with Gemini integration
├── mcp-bridge.js       # WebSocket bridge for MCP communication
├── public/
│   ├── index.html      # Chat interface
│   ├── styles.css      # UI styling
│   └── app.js          # Frontend JavaScript
├── uploads/            # Temporary uploaded files
├── sorted/             # Sorted output files
├── package.json        # Dependencies
├── .env.example        # Environment template
└── README.md           # This file
```

## API Endpoints

- `POST /api/chat` - Main chat endpoint with file upload
- `POST /api/simple-chat` - Text-only chat without file upload
- `GET /api/health` - Server health check
- `GET /sorted/:filename` - Download sorted files

## Troubleshooting

### MCP Bridge Connection Issues
- Ensure the MCP server is built: `cd ../sort-mcp-server && npm run build`
- Check that port 8080 is not in use
- Verify the MCP Bridge is running before starting the Express server

### Gemini API Issues
- Verify your API key is correct in `.env`
- Check API quotas in Google AI Studio
- Ensure you're using a compatible model (gemini-2.5-pro-preview-05-06)

### File Upload Issues
- Only CSV files are accepted
- Files should have a `.csv` extension
- First column should contain numeric values

### Server Not Starting
- Check that ports 3000 and 8080 are available
- Ensure all dependencies are installed: `npm install`
- Check Node.js version: `node --version` (should be 18+)

## Security Notes

- Never commit your `.env` file with API keys
- The `.gitignore` file is configured to exclude sensitive files
- Uploaded files are stored temporarily and should be cleaned periodically
- Consider adding authentication for production use

## Development

### Run in development mode with auto-reload:
```bash
npm run dev
```

### Test the MCP server directly:
```bash
cd ../sort-mcp-server
node test-sort.js
```

## License

MIT