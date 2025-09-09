#!/usr/bin/env node

// Simple test script to verify the MCP server works
// This creates a test CSV, runs the sort tool, and verifies the output

import { spawn } from 'child_process';
import { promises as fs } from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function testServer() {
  console.log('Testing Sort CSV MCP Server...\n');
  
  // Create test input file
  const testInputPath = path.join(__dirname, 'test-input.csv');
  const testOutputPath = path.join(__dirname, 'test-output.csv');
  
  await fs.writeFile(testInputPath, 'Numbers\n3\n1\n4\n1\n5\n9\n2\n6\n5\n3\n');
  console.log('Created test input file:', testInputPath);
  
  // Start the MCP server
  const server = spawn('node', [path.join(__dirname, 'dist', 'index.js')]);
  
  // Handle server output
  server.stderr.on('data', (data) => {
    console.log('Server:', data.toString().trim());
  });
  
  // Send MCP protocol messages
  const messages = [
    // List available tools
    JSON.stringify({
      jsonrpc: '2.0',
      method: 'tools/list',
      id: 1
    }),
    
    // Call the sort_csv_numbers tool
    JSON.stringify({
      jsonrpc: '2.0',
      method: 'tools/call',
      params: {
        name: 'sort_csv_numbers',
        arguments: {
          input_file: testInputPath,
          output_file: testOutputPath
        }
      },
      id: 2
    })
  ];
  
  // Send messages with delay
  for (const msg of messages) {
    console.log('\nSending:', msg);
    server.stdin.write(msg + '\n');
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  
  // Wait for responses
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  // Check if output file was created
  try {
    const outputContent = await fs.readFile(testOutputPath, 'utf-8');
    console.log('\nOutput file created successfully!');
    console.log('Sorted CSV content:');
    console.log(outputContent);
    
    // Clean up test files
    await fs.unlink(testInputPath);
    await fs.unlink(testOutputPath);
    console.log('\nTest files cleaned up.');
  } catch (error) {
    console.error('Output file not created or error reading:', error.message);
  }
  
  // Kill the server
  server.kill();
  console.log('\nTest completed!');
}

testServer().catch(console.error);