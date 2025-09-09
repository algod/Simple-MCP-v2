import MCPBridge from './mcp-bridge.js';

console.log('Starting MCP Bridge test...');
const bridge = new MCPBridge(8080);

try {
  bridge.start();
  console.log('MCP Bridge started successfully');
  
  // Keep running for 5 seconds then exit
  setTimeout(() => {
    console.log('Stopping MCP Bridge...');
    bridge.stop();
    process.exit(0);
  }, 5000);
} catch (error) {
  console.error('Error:', error);
  process.exit(1);
}