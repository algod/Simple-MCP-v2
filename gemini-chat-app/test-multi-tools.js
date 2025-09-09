#!/usr/bin/env node

import fs from 'fs/promises';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function testMultipleTools() {
  console.log('🧪 Testing Multiple MCP Tools\n');
  
  // Create test CSV
  const testCsvPath = path.join(__dirname, 'test-multi.csv');
  await fs.writeFile(testCsvPath, 'Numbers\n3\n1\n4\n1\n5\n');
  console.log('Created test CSV with: 3, 1, 4, 1, 5');
  
  // Test 1: Sort
  console.log('\n📊 Test 1: Sorting numbers...');
  const sortResponse = await fetch('http://localhost:3000/api/chat', {
    method: 'POST',
    body: createFormData(testCsvPath, 'Sort these numbers in descending order')
  });
  
  const sortResult = await sortResponse.json();
  if (sortResult.success) {
    console.log('✅ Sort successful!');
    console.log('Result:', sortResult.message);
    if (sortResult.sortedFile) {
      const sortedContent = await fetch(`http://localhost:3000${sortResult.sortedFile}`);
      const sortedText = await sortedContent.text();
      console.log('Sorted CSV:', sortedText.trim());
    }
  } else {
    console.log('❌ Sort failed:', sortResult.error);
  }
  
  // Test 2: Multiply
  console.log('\n🔢 Test 2: Multiplying numbers by 10...');
  const multiplyResponse = await fetch('http://localhost:3000/api/chat', {
    method: 'POST',
    body: createFormData(testCsvPath, 'Multiply all these numbers by 10')
  });
  
  const multiplyResult = await multiplyResponse.json();
  if (multiplyResult.success) {
    console.log('✅ Multiply successful!');
    console.log('Result:', multiplyResult.message);
    if (multiplyResult.sortedFile) {
      const multipliedContent = await fetch(`http://localhost:3000${multiplyResult.sortedFile}`);
      const multipliedText = await multipliedContent.text();
      console.log('Multiplied CSV:', multipliedText.trim());
    }
  } else {
    console.log('❌ Multiply failed:', multiplyResult.error);
  }
  
  // Clean up
  await fs.unlink(testCsvPath);
  console.log('\n✨ Test complete!');
}

function createFormData(filePath, message) {
  const formData = new FormData();
  const fileBuffer = fs.readFileSync(filePath);
  const blob = new Blob([fileBuffer], { type: 'text/csv' });
  formData.append('file', blob, path.basename(filePath));
  formData.append('message', message);
  return formData;
}

// Run test
testMultipleTools().catch(console.error);