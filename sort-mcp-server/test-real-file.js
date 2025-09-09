#!/usr/bin/env node

// Test with the actual CSV file

import { spawn } from 'child_process';
import { promises as fs } from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function testWithRealFile() {
  console.log('Testing with your actual CSV file...\n');
  
  const inputPath = '/Users/kumarayush/Projects/Simple MCP/Sort test - Sheet1.csv';
  const outputPath = '/Users/kumarayush/Projects/Simple MCP/sorted-output.csv';
  
  // Start the MCP server
  const server = spawn('node', [path.join(__dirname, 'dist', 'index.js')]);
  
  server.stderr.on('data', (data) => {
    console.log('Server:', data.toString().trim());
  });
  
  // Call the sort tool
  const callMessage = JSON.stringify({
    jsonrpc: '2.0',
    method: 'tools/call',
    params: {
      name: 'sort_csv_numbers',
      arguments: {
        input_file: inputPath,
        output_file: outputPath
      }
    },
    id: 1
  });
  
  console.log('Processing:', inputPath);
  server.stdin.write(callMessage + '\n');
  
  // Wait for processing
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  // Check output
  try {
    const outputContent = await fs.readFile(outputPath, 'utf-8');
    console.log('\nSorted output saved to:', outputPath);
    console.log('Content:');
    console.log(outputContent);
  } catch (error) {
    console.error('Error:', error.message);
  }
  
  server.kill();
  console.log('Done!');
}

testWithRealFile().catch(console.error);