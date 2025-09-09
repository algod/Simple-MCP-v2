#!/usr/bin/env node

import { spawn } from 'child_process';
import WebSocket from 'ws';
import path from 'path';
import { fileURLToPath } from 'url';
import fs from 'fs/promises';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function testSetup() {
  console.log('🧪 Testing Gemini CSV Sorter Setup\n');
  
  // Check MCP server is built
  console.log('1. Checking MCP server build...');
  try {
    await fs.access(path.join(__dirname, '..', 'sort-mcp-server', 'dist', 'index.js'));
    console.log('   ✅ MCP server is built\n');
  } catch {
    console.log('   ❌ MCP server not built. Run: cd ../sort-mcp-server && npm run build\n');
    return;
  }

  // Check .env file
  console.log('2. Checking environment configuration...');
  try {
    await fs.access(path.join(__dirname, '.env'));
    const envContent = await fs.readFile(path.join(__dirname, '.env'), 'utf-8');
    if (envContent.includes('your_gemini_api_key_here')) {
      console.log('   ⚠️  Please add your Gemini API key to .env file\n');
    } else {
      console.log('   ✅ .env file configured\n');
    }
  } catch {
    console.log('   ❌ .env file not found. Run: cp .env.example .env\n');
    return;
  }

  // Test MCP Bridge
  console.log('3. Testing MCP Bridge...');
  const bridge = spawn('node', [path.join(__dirname, 'mcp-bridge.js')]);
  
  await new Promise(resolve => setTimeout(resolve, 2000));

  try {
    const ws = new WebSocket('ws://localhost:8080');
    
    await new Promise((resolve, reject) => {
      ws.on('open', () => {
        console.log('   ✅ MCP Bridge running on port 8080\n');
        ws.close();
        resolve();
      });
      ws.on('error', (err) => {
        console.log('   ❌ MCP Bridge connection failed:', err.message, '\n');
        reject(err);
      });
    });
  } catch (error) {
    console.log('   Failed to connect to MCP Bridge\n');
  }

  bridge.kill();

  // Create test CSV
  console.log('4. Creating test CSV file...');
  const testCsvPath = path.join(__dirname, 'test-numbers.csv');
  await fs.writeFile(testCsvPath, 'Numbers\n7\n2\n9\n1\n5\n');
  console.log('   ✅ Test CSV created: test-numbers.csv\n');

  console.log('🎉 Setup test complete!\n');
  console.log('To start the application:');
  console.log('1. Terminal 1: npm run bridge');
  console.log('2. Terminal 2: npm start');
  console.log('3. Browser: http://localhost:3000');
  console.log('\nTest file available: test-numbers.csv');
}

testSetup().catch(console.error);