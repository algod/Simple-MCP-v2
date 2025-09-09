import { spawn } from 'child_process';
import WebSocket, { WebSocketServer } from 'ws';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

class MultiMCPBridge {
  constructor(port = 8080) {
    this.port = port;
    this.mcpServers = new Map(); // Map of server name to process
    this.wss = null;
    this.clients = new Set();
  }

  start() {
    // Start WebSocket server
    this.wss = new WebSocketServer({ port: this.port });
    console.log(`Multi-MCP Bridge WebSocket server started on port ${this.port}`);

    // Start both MCP servers
    this.startMCPServer('sort', path.join(__dirname, '..', 'sort-mcp-server', 'dist', 'index.js'));
    this.startMCPServer('multiply', path.join(__dirname, '..', 'multiply-mcp-server', 'dist', 'index.js'));

    // Handle WebSocket connections
    this.wss.on('connection', (ws) => {
      console.log('New WebSocket client connected');
      this.clients.add(ws);

      ws.on('message', async (message) => {
        try {
          const data = JSON.parse(message.toString());
          console.log('Received from client:', data);

          if (data.method === 'tools/list') {
            // Return all available tools from both servers
            ws.send(JSON.stringify({
              id: data.id,
              result: {
                tools: [
                  {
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
                  },
                  {
                    name: 'multiply_csv_numbers',
                    description: 'Multiply numbers from CSV file by 10',
                    inputSchema: {
                      type: 'object',
                      properties: {
                        input_file: { type: 'string' },
                        output_file: { type: 'string' }
                      },
                      required: ['input_file', 'output_file']
                    }
                  }
                ]
              }
            }));
          } else if (data.method === 'tools/call') {
            const toolName = data.params?.name;
            
            // Route to appropriate server based on tool name
            if (toolName === 'sort_csv_numbers') {
              const result = await this.callMCPTool('sort', data.params);
              ws.send(JSON.stringify({
                id: data.id,
                result: result
              }));
            } else if (toolName === 'multiply_csv_numbers') {
              const result = await this.callMCPTool('multiply', data.params);
              ws.send(JSON.stringify({
                id: data.id,
                result: result
              }));
            } else {
              ws.send(JSON.stringify({
                id: data.id,
                error: `Unknown tool: ${toolName}`
              }));
            }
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

  startMCPServer(name, serverPath) {
    const server = spawn('node', [serverPath]);
    
    server.stderr.on('data', (data) => {
      console.log(`MCP Server [${name}]:`, data.toString().trim());
    });

    server.on('error', (error) => {
      console.error(`MCP Server [${name}] error:`, error);
    });

    this.mcpServers.set(name, server);
    console.log(`Started MCP server: ${name}`);
  }

  async callMCPTool(serverName, params) {
    const server = this.mcpServers.get(serverName);
    if (!server) {
      throw new Error(`MCP server '${serverName}' not found`);
    }

    return new Promise((resolve, reject) => {
      const request = JSON.stringify({
        jsonrpc: '2.0',
        method: 'tools/call',
        params: params,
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
                server.stdout.removeListener('data', responseHandler);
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

      server.stdout.on('data', responseHandler);
      
      // Send request to MCP server
      server.stdin.write(request + '\n');

      // Timeout after 10 seconds
      setTimeout(() => {
        server.stdout.removeListener('data', responseHandler);
        reject(new Error(`MCP server ${serverName} timeout`));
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
    // Stop all MCP servers
    for (const [name, server] of this.mcpServers) {
      console.log(`Stopping MCP server: ${name}`);
      server.kill();
    }
    
    if (this.wss) {
      this.wss.close();
    }
  }
}

// Start the bridge if run directly
const isMainModule = process.argv[1] && import.meta.url.endsWith(path.basename(process.argv[1]));
if (isMainModule) {
  const bridge = new MultiMCPBridge(8080);
  bridge.start();

  process.on('SIGINT', () => {
    console.log('\nShutting down Multi-MCP Bridge...');
    bridge.stop();
    process.exit(0);
  });
  
  // Keep the process alive
  process.stdin.resume();
}

export default MultiMCPBridge;