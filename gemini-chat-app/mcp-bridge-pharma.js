import { spawn } from 'child_process';
import WebSocket, { WebSocketServer } from 'ws';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

class PharmaMCPBridge {
  constructor(port = 8080) {
    this.port = port;
    this.mcpServers = new Map();
    this.wss = null;
    this.clients = new Set();
    this.requestCallbacks = new Map();
  }

  start() {
    // Start WebSocket server
    this.wss = new WebSocketServer({ port: this.port });
    console.log(`Pharma MCP Bridge WebSocket server started on port ${this.port}`);

    // Start all MCP servers
    this.startNodeMCPServer('sort', path.join(__dirname, '..', 'sort-mcp-server', 'dist', 'index.js'));
    this.startNodeMCPServer('multiply', path.join(__dirname, '..', 'multiply-mcp-server', 'dist', 'index.js'));
    this.startPythonMCPServer('pharma', path.join(__dirname, '..', 'pharma_drivers_mcp', 'mcp_real.py'));

    // Handle WebSocket connections
    this.wss.on('connection', (ws) => {
      console.log('New WebSocket client connected');
      this.clients.add(ws);

      ws.on('message', async (message) => {
        let data = null;
        try {
          data = JSON.parse(message.toString());
          console.log('Received from client:', data);

          if (data.method === 'tools/list') {
            ws.send(JSON.stringify({
              id: data.id,
              result: await this.getAllTools()
            }));
          } else if (data.method === 'tools/call') {
            const result = await this.handleToolCall(data.params);
            ws.send(JSON.stringify({
              id: data.id,
              result: result
            }));
          } else if (data.method === 'resources/list') {
            const result = await this.getPharmaResources();
            ws.send(JSON.stringify({
              id: data.id,
              result: result
            }));
          } else if (data.method === 'resources/read') {
            const result = await this.readPharmaResource(data.params);
            ws.send(JSON.stringify({
              id: data.id,
              result: result
            }));
          }
        } catch (error) {
          console.error('Error processing message:', error);
          ws.send(JSON.stringify({ 
            id: data?.id,
            error: error.message 
          }));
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

  startNodeMCPServer(name, serverPath) {
    const server = spawn('node', [serverPath]);
    
    server.stderr.on('data', (data) => {
      console.log(`MCP Server [${name}]:`, data.toString().trim());
    });

    server.on('error', (error) => {
      console.error(`MCP Server [${name}] error:`, error);
    });

    this.mcpServers.set(name, { 
      process: server, 
      type: 'node' 
    });
    console.log(`Started Node.js MCP server: ${name}`);
  }

  startPythonMCPServer(name, scriptPath) {
    // Use python3 to run the wrapper script
    const server = spawn('python3', [scriptPath], {
      env: { ...process.env, PYTHONUNBUFFERED: '1' }
    });
    
    let responseBuffer = '';
    
    // Handle stdout (JSON-RPC responses)
    server.stdout.on('data', (data) => {
      responseBuffer += data.toString();
      const lines = responseBuffer.split('\n');
      
      for (let i = 0; i < lines.length - 1; i++) {
        const line = lines[i].trim();
        if (line) {
          try {
            const response = JSON.parse(line);
            if (response.id && this.requestCallbacks.has(response.id)) {
              const callback = this.requestCallbacks.get(response.id);
              this.requestCallbacks.delete(response.id);
              callback(response);
            }
          } catch (e) {
            console.error(`Failed to parse response from ${name}:`, e);
          }
        }
      }
      responseBuffer = lines[lines.length - 1];
    });

    // Handle stderr (logging)
    server.stderr.on('data', (data) => {
      console.log(`Python MCP Server [${name}]:`, data.toString().trim());
    });

    server.on('error', (error) => {
      console.error(`Python MCP Server [${name}] error:`, error);
    });

    this.mcpServers.set(name, { 
      process: server, 
      type: 'python' 
    });
    console.log(`Started Python MCP server: ${name}`);

    // Initialize the Python server
    this.callPythonMCP('pharma', 'initialize', {});
  }

  async getAllTools() {
    const tools = [];
    
    // Node.js tools (sort and multiply)
    tools.push(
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
    );

    // Get Python pharma tools
    try {
      const pharmaTools = await this.callPythonMCP('pharma', 'tools/list', {});
      if (pharmaTools?.tools) {
        tools.push(...pharmaTools.tools);
      }
    } catch (error) {
      console.error('Failed to get pharma tools:', error);
    }

    return { tools };
  }

  async handleToolCall(params) {
    const toolName = params?.name;
    
    // Route to appropriate server
    if (toolName === 'sort_csv_numbers') {
      return await this.callNodeMCP('sort', params);
    } else if (toolName === 'multiply_csv_numbers') {
      return await this.callNodeMCP('multiply', params);
    } else if (toolName && ['train_xgboost_model', 'optimize_hyperparameters', 
                             'generate_drivers_analysis', 'create_executive_report'].includes(toolName)) {
      return await this.callPythonMCP('pharma', 'tools/call', params);
    } else {
      throw new Error(`Unknown tool: ${toolName}`);
    }
  }

  async getPharmaResources() {
    return await this.callPythonMCP('pharma', 'resources/list', {});
  }

  async readPharmaResource(params) {
    return await this.callPythonMCP('pharma', 'resources/read', params);
  }

  async callNodeMCP(serverName, params) {
    const serverInfo = this.mcpServers.get(serverName);
    if (!serverInfo || serverInfo.type !== 'node') {
      throw new Error(`Node MCP server '${serverName}' not found`);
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
        
        const lines = responseBuffer.split('\n');
        for (let i = 0; i < lines.length - 1; i++) {
          const line = lines[i].trim();
          if (line) {
            try {
              const response = JSON.parse(line);
              if (response.id && response.result) {
                serverInfo.process.stdout.removeListener('data', responseHandler);
                resolve(response.result);
                return;
              }
            } catch (e) {
              // Continue buffering
            }
          }
        }
        responseBuffer = lines[lines.length - 1];
      };

      serverInfo.process.stdout.on('data', responseHandler);
      serverInfo.process.stdin.write(request + '\n');

      setTimeout(() => {
        serverInfo.process.stdout.removeListener('data', responseHandler);
        reject(new Error(`Node MCP server ${serverName} timeout`));
      }, 30000); // 30 second timeout for pharma operations
    });
  }

  async callPythonMCP(serverName, method, params) {
    const serverInfo = this.mcpServers.get(serverName);
    if (!serverInfo || serverInfo.type !== 'python') {
      throw new Error(`Python MCP server '${serverName}' not found`);
    }

    return new Promise((resolve, reject) => {
      const requestId = Date.now() + Math.random();
      const request = {
        jsonrpc: '2.0',
        method: method,
        params: params,
        id: requestId
      };

      // Set up callback for response
      this.requestCallbacks.set(requestId, (response) => {
        if (response.error) {
          reject(new Error(response.error.message || 'Python MCP error'));
        } else {
          resolve(response.result);
        }
      });

      // Send request
      const requestStr = JSON.stringify(request) + '\n';
      serverInfo.process.stdin.write(requestStr);

      // Timeout after 60 seconds (pharma operations can be slow)
      setTimeout(() => {
        if (this.requestCallbacks.has(requestId)) {
          this.requestCallbacks.delete(requestId);
          reject(new Error(`Python MCP server ${serverName} timeout`));
        }
      }, 60000);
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
    for (const [name, serverInfo] of this.mcpServers) {
      console.log(`Stopping MCP server: ${name}`);
      serverInfo.process.kill();
    }
    
    if (this.wss) {
      this.wss.close();
    }
  }
}

// Start the bridge if run directly
const isMainModule = process.argv[1] && import.meta.url.endsWith(path.basename(process.argv[1]));
if (isMainModule) {
  const bridge = new PharmaMCPBridge(8080);
  bridge.start();

  process.on('SIGINT', () => {
    console.log('\nShutting down Pharma MCP Bridge...');
    bridge.stop();
    process.exit(0);
  });
  
  // Keep the process alive
  process.stdin.resume();
}

export default PharmaMCPBridge;