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
app.use('/reports', express.static(path.join(__dirname, '..', 'pharma_drivers_mcp')));

// WebSocket connection to MCP Bridge
let mcpBridge = null;
let mcpBridgeReady = false;

function connectToMCPBridge() {
  return new Promise((resolve, reject) => {
    mcpBridge = new WebSocket('ws://localhost:8080');
    
    mcpBridge.on('open', () => {
      console.log('Connected to Pharma MCP Bridge');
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

// Call MCP tool via bridge
async function callMCPTool(toolName, args) {
  if (!mcpBridgeReady) {
    throw new Error('MCP Bridge not connected');
  }

  return new Promise((resolve, reject) => {
    const request = {
      id: Date.now(),
      method: 'tools/call',
      params: {
        name: toolName,
        arguments: args
      }
    };

    const responseHandler = (data) => {
      try {
        const response = JSON.parse(data.toString());
        if (response.id === request.id) {
          mcpBridge.removeListener('message', responseHandler);
          if (response.error) {
            reject(new Error(response.error));
          } else {
            resolve(response.result);
          }
        }
      } catch (error) {
        console.error('Error parsing response:', error);
      }
    };

    mcpBridge.on('message', responseHandler);
    mcpBridge.send(JSON.stringify(request));

    // Timeout after 60 seconds (pharma operations can be slow)
    setTimeout(() => {
      mcpBridge.removeListener('message', responseHandler);
      reject(new Error('MCP tool timeout'));
    }, 60000);
  });
}

// Routes

// Health check
app.get('/health', (req, res) => {
  res.json({ 
    status: 'ok', 
    mcpBridge: mcpBridgeReady,
    services: {
      gemini: !!process.env.GEMINI_API_KEY,
      mcpBridge: mcpBridgeReady
    }
  });
});

// List available tools
app.get('/api/tools', async (req, res) => {
  try {
    if (!mcpBridgeReady) {
      throw new Error('MCP Bridge not connected');
    }

    const request = {
      id: Date.now(),
      method: 'tools/list',
      params: {}
    };

    const tools = await new Promise((resolve, reject) => {
      const responseHandler = (data) => {
        try {
          const response = JSON.parse(data.toString());
          if (response.id === request.id) {
            mcpBridge.removeListener('message', responseHandler);
            resolve(response.result);
          }
        } catch (error) {
          reject(error);
        }
      };

      mcpBridge.on('message', responseHandler);
      mcpBridge.send(JSON.stringify(request));

      setTimeout(() => {
        mcpBridge.removeListener('message', responseHandler);
        reject(new Error('Timeout getting tools'));
      }, 5000);
    });

    res.json(tools);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Upload and process CSV file
app.post('/api/process', upload.single('file'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No file uploaded' });
    }

    const { operation } = req.body;
    const inputPath = req.file.path;
    const outputDir = path.join(__dirname, 'sorted');
    await fs.mkdir(outputDir, { recursive: true });
    const outputPath = path.join(outputDir, `processed-${req.file.filename}`);

    let result;
    if (operation === 'sort') {
      result = await callMCPTool('sort_csv_numbers', {
        input_file: inputPath,
        output_file: outputPath
      });
    } else if (operation === 'multiply') {
      result = await callMCPTool('multiply_csv_numbers', {
        input_file: inputPath,
        output_file: outputPath
      });
    } else {
      throw new Error('Invalid operation');
    }

    res.json({ 
      success: true, 
      result,
      outputFile: `/sorted/${path.basename(outputPath)}`
    });
  } catch (error) {
    console.error('Processing error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Pharmaceutical sales analysis endpoints

// Train XGBoost model
app.post('/api/pharma/train', upload.single('file'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No file uploaded' });
    }

    const result = await callMCPTool('train_xgboost_model', {
      data_path: req.file.path,
      target_column: req.body.target_column || 'weekly_sales',
      test_size: parseFloat(req.body.test_size) || 0.2
    });

    res.json({ 
      success: true, 
      result,
      message: 'Model trained successfully'
    });
  } catch (error) {
    console.error('Training error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Optimize hyperparameters
app.post('/api/pharma/optimize', upload.single('file'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No file uploaded' });
    }

    const result = await callMCPTool('optimize_hyperparameters', {
      data_path: req.file.path,
      target_column: req.body.target_column || 'weekly_sales',
      n_trials: parseInt(req.body.n_trials) || 50,
      cv_folds: parseInt(req.body.cv_folds) || 5
    });

    res.json({ 
      success: true, 
      result,
      message: 'Hyperparameters optimized successfully'
    });
  } catch (error) {
    console.error('Optimization error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Generate drivers analysis
app.post('/api/pharma/analyze', upload.single('file'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No file uploaded' });
    }

    const result = await callMCPTool('generate_drivers_analysis', {
      data_path: req.file.path,
      use_optimized_model: req.body.use_optimized_model !== 'false',
      top_n_features: parseInt(req.body.top_n_features) || 20
    });

    res.json({ 
      success: true, 
      result,
      message: 'Drivers analysis completed'
    });
  } catch (error) {
    console.error('Analysis error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Generate executive report
app.post('/api/pharma/report', async (req, res) => {
  try {
    const outputPath = path.join(__dirname, '..', 'pharma_drivers_mcp', `report_${Date.now()}.html`);
    
    const result = await callMCPTool('create_executive_report', {
      output_path: outputPath,
      include_technical_appendix: req.body.include_technical !== 'false'
    });

    // Read the generated report
    const reportContent = await fs.readFile(outputPath, 'utf-8');

    res.json({ 
      success: true, 
      result,
      reportPath: `/reports/${path.basename(outputPath)}`,
      reportContent
    });
  } catch (error) {
    console.error('Report generation error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Chat with Gemini about analysis
app.post('/api/chat', async (req, res) => {
  try {
    const { message, context } = req.body;
    
    // Create context-aware prompt
    let prompt = message;
    if (context) {
      prompt = `Given this pharmaceutical sales analysis context:\n${JSON.stringify(context, null, 2)}\n\nUser question: ${message}`;
    }

    const model = genAI.getGenerativeModel({ model: 'gemini-1.5-flash' });
    const result = await model.generateContent(prompt);
    const response = result.response.text();

    res.json({ response });
  } catch (error) {
    console.error('Gemini chat error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Get model metrics
app.get('/api/pharma/metrics', async (req, res) => {
  try {
    const request = {
      id: Date.now(),
      method: 'resources/read',
      params: { uri: 'model://latest/metrics' }
    };

    const result = await new Promise((resolve, reject) => {
      const responseHandler = (data) => {
        try {
          const response = JSON.parse(data.toString());
          if (response.id === request.id) {
            mcpBridge.removeListener('message', responseHandler);
            resolve(response.result);
          }
        } catch (error) {
          reject(error);
        }
      };

      mcpBridge.on('message', responseHandler);
      mcpBridge.send(JSON.stringify(request));

      setTimeout(() => {
        mcpBridge.removeListener('message', responseHandler);
        reject(new Error('Timeout getting metrics'));
      }, 5000);
    });

    res.json(result);
  } catch (error) {
    console.error('Metrics error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Start server
async function startServer() {
  try {
    await connectToMCPBridge();
    app.listen(port, () => {
      console.log(`Pharma-enabled Gemini chat app running at http://localhost:${port}`);
      console.log('MCP Bridge connected and ready');
      console.log('\nAvailable endpoints:');
      console.log('  POST /api/pharma/train - Train XGBoost model');
      console.log('  POST /api/pharma/optimize - Optimize hyperparameters');
      console.log('  POST /api/pharma/analyze - Generate drivers analysis');
      console.log('  POST /api/pharma/report - Create executive report');
      console.log('  GET /api/pharma/metrics - Get model metrics');
      console.log('  POST /api/chat - Chat with Gemini about results');
    });
  } catch (error) {
    console.error('Failed to start server:', error);
    console.log('Make sure to run: npm run bridge-pharma');
    process.exit(1);
  }
}

startServer();