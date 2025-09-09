import { spawn } from 'child_process';
import WebSocket, { WebSocketServer } from 'ws';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

class MCPBridge {
  constructor(port = 8080) {
    this.port = port;
    this.mcpServer = null;
    this.wss = null;
    this.clients = new Set();
    this.messageQueue = [];
    this.isProcessing = false;
  }

  start() {
    // Start WebSocket server
    this.wss = new WebSocketServer({ port: this.port });
    console.log(`MCP Bridge WebSocket server started on port ${this.port}`);

    // Start MCP server subprocess
    const mcpServerPath = path.join(__dirname, '..', 'sort-mcp-server', 'dist', 'index.js');
    this.mcpServer = spawn('node', [mcpServerPath]);

    this.mcpServer.stderr.on('data', (data) => {
      console.log('MCP Server:', data.toString().trim());
    });

    this.mcpServer.stdout.on('data', (data) => {
      const response = data.toString();
      // Broadcast response to all connected clients
      this.broadcast(response);
    });

    this.mcpServer.on('error', (error) => {
      console.error('MCP Server error:', error);
      this.broadcast(JSON.stringify({ error: error.message }));
    });

    // Handle WebSocket connections
    this.wss.on('connection', (ws) => {
      console.log('New WebSocket client connected');
      this.clients.add(ws);

      ws.on('message', async (message) => {
        try {
          const data = JSON.parse(message.toString());
          console.log('Received from client:', data);

          if (data.method === 'tools/call' && data.params?.name === 'sort_csv_numbers') {
            // Handle sort CSV request
            const result = await this.callMCPTool(data.params.arguments);
            ws.send(JSON.stringify({
              id: data.id,
              result: result
            }));
          } else if (data.method === 'tools/list') {
            // Return available tools
            ws.send(JSON.stringify({
              id: data.id,
              result: {
                tools: [{
                  name: 'sort_csv_numbers',
                  description: 'Sort numbers from CSV file in descending order',
                  inputSchema: {
                    type: 'object',
                    properties: {
                      input_file: { type: 'string' },
                      output_file: { type: 'string' }
                    },
                    required: ['input_file', 'output_file']
                  }
                }]
              }
            }));
          }
        } catch (error) {
          console.error('Error processing message:', error);
          ws.send(JSON.stringify({ error: error.message }));
        }
      });

      ws.on('close', () => {
        console.log('Client disconnected');
        this.clients.delete(ws);
      });

      ws.on('error', (error) => {
        console.error('WebSocket error:', error);
        this.clients.delete(ws);
      });
    });
  }

  async callMCPTool(args) {
    return new Promise((resolve, reject) => {
      const request = JSON.stringify({
        jsonrpc: '2.0',
        method: 'tools/call',
        params: {
          name: 'sort_csv_numbers',
          arguments: args
        },
        id: Date.now()
      });

      let responseBuffer = '';
      
      const responseHandler = (data) => {
        responseBuffer += data.toString();
        
        // Try to parse complete JSON responses
        const lines = responseBuffer.split('\n');
        for (let i = 0; i < lines.length - 1; i++) {
          const line = lines[i].trim();
          if (line) {
            try {
              const response = JSON.parse(line);
              if (response.id && response.result) {
                this.mcpServer.stdout.removeListener('data', responseHandler);
                resolve(response.result);
                return;
              }
            } catch (e) {
              // Not a complete JSON yet, continue buffering
            }
          }
        }
        // Keep the last incomplete line in buffer
        responseBuffer = lines[lines.length - 1];
      };

      this.mcpServer.stdout.on('data', responseHandler);
      
      // Send request to MCP server
      this.mcpServer.stdin.write(request + '\n');

      // Timeout after 10 seconds
      setTimeout(() => {
        this.mcpServer.stdout.removeListener('data', responseHandler);
        reject(new Error('MCP server timeout'));
      }, 10000);
    });
  }

  broadcast(message) {
    this.clients.forEach((client) => {
      if (client.readyState === WebSocket.OPEN) {
        client.send(message);
      }
    });
  }

  stop() {
    if (this.mcpServer) {
      this.mcpServer.kill();
    }
    if (this.wss) {
      this.wss.close();
    }
  }
}

// Start the bridge if run directly
if (import.meta.url === `file://${process.argv[1]}`) {
  const bridge = new MCPBridge(8080);
  bridge.start();

  process.on('SIGINT', () => {
    console.log('\nShutting down MCP Bridge...');
    bridge.stop();
    process.exit(0);
  });
}

export default MCPBridge;