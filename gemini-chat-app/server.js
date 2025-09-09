import express from 'express';
import multer from 'multer';
import { GoogleGenerativeAI } from '@google/generative-ai';
import WebSocket from 'ws';
import path from 'path';
import { fileURLToPath } from 'url';
import fs from 'fs/promises';
import dotenv from 'dotenv';

dotenv.config();

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const app = express();
const port = process.env.PORT || 3000;

// Initialize Gemini
const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

// Configure file upload
const storage = multer.diskStorage({
  destination: async (req, file, cb) => {
    const uploadPath = path.join(__dirname, 'uploads');
    await fs.mkdir(uploadPath, { recursive: true });
    cb(null, uploadPath);
  },
  filename: (req, file, cb) => {
    const uniqueName = `${Date.now()}-${file.originalname}`;
    cb(null, uniqueName);
  }
});

const upload = multer({ 
  storage,
  fileFilter: (req, file, cb) => {
    if (file.mimetype === 'text/csv' || file.originalname.endsWith('.csv')) {
      cb(null, true);
    } else {
      cb(new Error('Only CSV files are allowed'));
    }
  }
});

// Middleware
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));
app.use('/sorted', express.static(path.join(__dirname, 'sorted')));

// WebSocket connection to MCP Bridge
let mcpBridge = null;
let mcpBridgeReady = false;

function connectToMCPBridge() {
  return new Promise((resolve, reject) => {
    mcpBridge = new WebSocket('ws://localhost:8080');
    
    mcpBridge.on('open', () => {
      console.log('Connected to MCP Bridge');
      mcpBridgeReady = true;
      resolve();
    });

    mcpBridge.on('error', (error) => {
      console.error('MCP Bridge connection error:', error);
      mcpBridgeReady = false;
      reject(error);
    });

    mcpBridge.on('close', () => {
      console.log('MCP Bridge connection closed');
      mcpBridgeReady = false;
      // Reconnect after 5 seconds
      setTimeout(connectToMCPBridge, 5000);
    });
  });
}

// Call MCP tool via bridge (now supports multiple tools)
async function callMCPTool(inputFile, outputFile, toolName = 'sort_csv_numbers') {
  if (!mcpBridgeReady) {
    throw new Error('MCP Bridge not connected');
  }

  return new Promise((resolve, reject) => {
    const request = {
      id: Date.now(),
      method: 'tools/call',
      params: {
        name: toolName,
        arguments: {
          input_file: inputFile,
          output_file: outputFile
        }
      }
    };

    const responseHandler = (data) => {
      try {
        const response = JSON.parse(data.toString());
        if (response.id === request.id) {
          mcpBridge.off('message', responseHandler);
          if (response.error) {
            reject(new Error(response.error));
          } else {
            resolve(response.result);
          }
        }
      } catch (error) {
        console.error('Error parsing MCP response:', error);
      }
    };

    mcpBridge.on('message', responseHandler);
    mcpBridge.send(JSON.stringify(request));

    // Timeout after 10 seconds
    setTimeout(() => {
      mcpBridge.off('message', responseHandler);
      reject(new Error('MCP tool timeout'));
    }, 10000);
  });
}

// Define tools for Gemini
const csvTools = {
  functionDeclarations: [
    {
      name: 'sort_csv_numbers',
      description: 'Sort numbers from a CSV file in descending order',
      parameters: {
        type: 'object',
        properties: {
          filename: {
            type: 'string',
            description: 'The name of the CSV file to sort'
          }
        },
        required: ['filename']
      }
    },
    {
      name: 'multiply_csv_numbers',
      description: 'Multiply all numbers in a CSV file by 10',
      parameters: {
        type: 'object',
        properties: {
          filename: {
            type: 'string',
            description: 'The name of the CSV file to multiply'
          }
        },
        required: ['filename']
      }
    }
  ]
};

// Chat endpoint with file upload
app.post('/api/chat', upload.single('file'), async (req, res) => {
  try {
    const { message } = req.body;
    let uploadedFile = null;
    
    if (req.file) {
      uploadedFile = req.file;
      console.log('File uploaded:', uploadedFile.filename);
    }

    // Initialize Gemini model with tools
    const model = genAI.getGenerativeModel({
      model: 'gemini-2.5-pro-preview-05-06',
      tools: [csvTools]
    });

    // Create chat session
    const chat = model.startChat();

    // Prepare the message
    let userMessage = message || 'I uploaded a CSV file with numbers. Please sort them in descending order.';
    if (uploadedFile) {
      userMessage += ` The file is named: ${uploadedFile.filename}`;
    }

    // Send message to Gemini
    const result = await chat.sendMessage(userMessage);
    const response = result.response;

    // Process function calls in a loop to support chaining
    let currentResponse = response;
    let allProcessedFiles = [];
    let allMcpResults = [];
    let lastInputFile = path.join(__dirname, 'uploads', uploadedFile.filename);
    
    // Keep processing function calls until there are none left
    while (true) {
      const functionCalls = currentResponse.functionCalls();
      
      if (!functionCalls || functionCalls.length === 0) {
        // No more function calls, we're done
        break;
      }
      
      // Process all function calls in this response
      const functionResponseParts = [];
      
      for (const functionCall of functionCalls) {
        const toolName = functionCall.name;
        
        if (toolName === 'sort_csv_numbers' || toolName === 'multiply_csv_numbers') {
          // Execute the appropriate MCP tool
          const prefix = toolName === 'sort_csv_numbers' ? 'sorted' : 'multiplied';
          const outputFilename = `${prefix}-${Date.now()}.csv`;
          const outputPath = path.join(__dirname, 'sorted', outputFilename);

          try {
            // Call MCP server via bridge with the appropriate tool name
            const mcpResult = await callMCPTool(lastInputFile, outputPath, toolName);
            
            // Add to results
            allProcessedFiles.push(`/sorted/${outputFilename}`);
            allMcpResults.push(mcpResult);
            
            // Use this output as input for next operation (chaining)
            lastInputFile = outputPath;
            
            // Add function response
            functionResponseParts.push({
              functionResponse: {
                name: toolName,
                response: mcpResult
              }
            });
            
          } catch (error) {
            console.error('MCP tool error:', error);
            // Add error response
            functionResponseParts.push({
              functionResponse: {
                name: toolName,
                response: { error: error.message }
              }
            });
          }
        }
      }
      
      // Send function responses back to Gemini and get next response
      if (functionResponseParts.length > 0) {
        const nextResult = await chat.sendMessage(functionResponseParts);
        currentResponse = nextResult.response;
      } else {
        break; // No valid function calls processed
      }
    }
    
    // Get final text from Gemini
    const finalText = currentResponse.text();
    
    // Return results to user
    if (allProcessedFiles.length > 0) {
      res.json({
        success: true,
        message: finalText,
        sortedFile: allProcessedFiles[allProcessedFiles.length - 1], // Latest file
        allFiles: allProcessedFiles, // All processed files
        mcpResponse: allMcpResults
      });
    } else {
      // No function calls were made
      res.json({
        success: true,
        message: finalText
      });
    }

  } catch (error) {
    console.error('Chat error:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// Simple chat endpoint without file
app.post('/api/simple-chat', async (req, res) => {
  try {
    const { message } = req.body;
    
    const model = genAI.getGenerativeModel({
      model: 'gemini-2.5-pro-preview-05-06'
    });

    const result = await model.generateContent(message);
    const response = result.response;
    
    res.json({
      success: true,
      message: response.text()
    });

  } catch (error) {
    console.error('Simple chat error:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// Health check
app.get('/api/health', (req, res) => {
  res.json({
    status: 'ok',
    mcpBridge: mcpBridgeReady ? 'connected' : 'disconnected'
  });
});

// Start server
async function startServer() {
  try {
    // Connect to MCP Bridge
    await connectToMCPBridge();
    
    // Start Express server
    app.listen(port, () => {
      console.log(`Server running at http://localhost:${port}`);
      console.log('Make sure to set GEMINI_API_KEY in .env file');
    });
  } catch (error) {
    console.error('Failed to start server:', error);
    console.log('Make sure MCP Bridge is running (node mcp-bridge.js)');
    process.exit(1);
  }
}

startServer();