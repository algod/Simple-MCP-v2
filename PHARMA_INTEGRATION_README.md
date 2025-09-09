# Pharmaceutical Sales Analysis - Gemini Chat App Integration

## Overview
This integration connects the Pharmaceutical Sales Drivers Analysis MCP server with your Gemini chat app, enabling AI-powered analysis of HCP sales data through a web interface.

## Architecture

```
┌─────────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Gemini Chat App    │────▶│   MCP Bridge     │────▶│  Python MCP     │
│  (Node.js/Express)  │◀────│  (WebSocket)     │◀────│  (XGBoost/SHAP) │
└─────────────────────┘     └──────────────────┘     └─────────────────┘
                                     │
                                     ▼
                            ┌──────────────────┐
                            │  Node.js MCPs    │
                            │  (Sort/Multiply) │
                            └──────────────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
# Python dependencies (if not installed)
pip3 install -r pharma_drivers_mcp/requirements.txt

# Node.js dependencies
cd gemini-chat-app
npm install
cd ..
```

### 2. Set up Environment Variables

Create or update `gemini-chat-app/.env`:
```
GEMINI_API_KEY=your_gemini_api_key_here
PORT=3000
```

### 3. Start the Application

```bash
# Easy way - use the startup script
./start-pharma-app.sh

# OR manually start each component:

# Terminal 1: Start MCP Bridge
cd gemini-chat-app
npm run bridge-pharma

# Terminal 2: Start Web Server
cd gemini-chat-app
node server-pharma.js
```

### 4. Access the Application

Open your browser and navigate to:
```
http://localhost:3000/pharma.html
```

## Features

### 1. Data Upload
- Drag & drop or browse CSV files
- Supports HCP sales data format
- Automatic validation

### 2. Model Training
- XGBoost baseline model
- Pharmaceutical-specific features
- Real-time performance metrics

### 3. Hyperparameter Optimization
- Bayesian optimization with Optuna
- 50 trials by default
- Cross-validation with time series split

### 4. SHAP Analysis
- Top 20 drivers identification
- Feature importance visualization
- Business insights generation

### 5. Executive Reporting
- Professional HTML reports
- SHAP visualizations
- Actionable recommendations

### 6. AI Chat Integration
- Context-aware Gemini responses
- Analysis interpretation
- Strategic recommendations

## File Structure

```
Simple MCP v2/
├── pharma_drivers_mcp/
│   ├── server.py              # FastMCP server
│   ├── mcp_wrapper.py         # JSON-RPC wrapper
│   ├── tools/                 # XGBoost, Optuna, SHAP
│   └── utils/                 # Data processing
│
├── gemini-chat-app/
│   ├── mcp-bridge-pharma.js  # Extended MCP bridge
│   ├── server-pharma.js      # Enhanced server
│   └── public/
│       └── pharma.html       # Web UI
│
├── mock_hcp_sales_data.csv   # Sample data
└── start-pharma-app.sh       # Startup script
```

## Using the Mock Data

A sample dataset is provided: `mock_hcp_sales_data.csv`

This includes:
- 52 weeks of data
- 200 HCPs across 15 territories
- Promotional activities (email, webinars, rep visits)
- Managed care variables (formulary, copay)
- Patient mix metrics

## API Endpoints

### Pharma-Specific Endpoints

```javascript
POST /api/pharma/train       // Train XGBoost model
POST /api/pharma/optimize    // Optimize hyperparameters
POST /api/pharma/analyze     // Generate SHAP analysis
POST /api/pharma/report      // Create executive report
GET  /api/pharma/metrics     // Get model metrics
POST /api/chat              // Chat with Gemini
```

## MCP Tools Available

1. **train_xgboost_model** - Train baseline model
2. **optimize_hyperparameters** - Bayesian optimization
3. **generate_drivers_analysis** - SHAP analysis
4. **create_executive_report** - Generate HTML report

## Troubleshooting

### MCP Bridge Not Connecting
```bash
# Check if Python server is running
ps aux | grep mcp_wrapper.py

# Check Node.js bridge
ps aux | grep mcp-bridge-pharma
```

### Python Dependencies Missing
```bash
pip3 install pandas numpy xgboost optuna shap matplotlib seaborn
```

### Port Already in Use
```bash
# Change port in .env file
PORT=3001

# Or kill existing process
lsof -i :3000
kill -9 <PID>
```

### File Upload Issues
- Ensure CSV format is correct
- Check file permissions
- Verify uploads/ directory exists

## Development

### Adding New Tools

1. Add tool to `pharma_drivers_mcp/server.py`
2. Update `mcp_wrapper.py` with tool definition
3. Add route in `server-pharma.js`
4. Update UI in `pharma.html`

### Customizing Analysis

Edit `pharma_drivers_mcp/tools/` files:
- `train_model.py` - Model parameters
- `optimize.py` - Optimization settings
- `analyze.py` - SHAP configuration

## Security Considerations

- Never commit API keys
- Validate file uploads
- Sanitize user inputs
- Use environment variables
- Implement rate limiting for production

## Performance Tips

- Use sample_size parameter for large datasets
- Reduce n_trials for faster optimization
- Cache model results
- Implement progress indicators

## Support

For issues:
1. Check console logs
2. Verify dependencies
3. Test with mock data
4. Review error messages

## License

MIT License - See individual component licenses

---

**Built with:** XGBoost, SHAP, Optuna, FastMCP, Express, Gemini API