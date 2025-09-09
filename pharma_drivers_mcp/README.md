# Pharmaceutical Sales Drivers Analysis MCP Server

An MCP (Model Context Protocol) enabled module for autonomous XGBoost-based drivers analysis of pharmaceutical HCP (Healthcare Professional) sales data. This server provides AI agents with tools to train, optimize, and analyze sales drivers using advanced machine learning techniques.

## Overview

This MCP server enables AI assistants to:
- Train XGBoost models on pharmaceutical sales data
- Optimize hyperparameters using Bayesian optimization (Optuna)
- Generate SHAP-based drivers analysis with visualizations
- Create executive-ready reports with actionable insights
- Handle pharmaceutical-specific features and metrics

## Features

### 1. Pharmaceutical-Specific Data Processing
- **HCP Segmentation**: High/Medium/Low/New prescriber analysis
- **Promotional Activities**: Email, webinars, rep visits, samples, conferences
- **Managed Care Dynamics**: Formulary tiers, prior auth, copay analysis
- **Patient Mix**: New/continuing/switched patient tracking
- **Temporal Features**: Seasonality, lag effects, rolling averages
- **Competitive Intelligence**: Market share, share of voice metrics

### 2. Advanced ML Capabilities
- **XGBoost Training**: Optimized for time-series sales forecasting
- **Optuna Optimization**: Bayesian hyperparameter tuning with pruning
- **SHAP Analysis**: Feature importance and interaction effects
- **Cross-Validation**: Time-series aware validation strategies

### 3. Business Intelligence
- **Executive Reports**: HTML reports with visualizations
- **ROI Analysis**: Promotional spend effectiveness
- **Channel Attribution**: Digital vs traditional channel impact
- **Segment-Specific Insights**: Tailored recommendations by HCP type

## Installation

### Prerequisites
```bash
# Python 3.8+ required
python --version

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Required Packages
Create a `requirements.txt` file:
```txt
mcp
fastmcp
xgboost>=1.7.0
optuna>=3.0.0
shap>=0.42.0
pandas>=1.5.0
numpy>=1.23.0
scikit-learn>=1.2.0
matplotlib>=3.6.0
seaborn>=0.12.0
```

## Quick Start

### 1. Generate Sample Data
```python
from utils.sample_data_generator import generate_sample_pharma_data

# Generate test data
df = generate_sample_pharma_data(
    n_weeks=52,
    n_hcps=100,
    n_territories=10,
    output_path="./data/sample_pharma_sales.csv"
)
```

### 2. Start the MCP Server
```bash
python server.py
```

### 3. Connect with Claude Desktop
Add to your Claude Desktop configuration (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "pharma_drivers": {
      "command": "python",
      "args": ["/path/to/pharma_drivers_mcp/server.py"],
      "env": {}
    }
  }
}
```

## MCP Tools Available

### 1. `train_xgboost_model`
Train an XGBoost model on pharmaceutical sales data.

**Parameters:**
- `data_path`: Path to CSV/Parquet file
- `target_column`: Target variable name (default: "weekly_sales")
- `test_size`: Test set proportion (default: 0.2)
- `random_state`: Random seed (default: 42)

**Example:**
```python
result = await train_xgboost_model(
    data_path="./data/sample_pharma_sales.csv",
    target_column="weekly_sales"
)
```

### 2. `optimize_hyperparameters`
Optimize model hyperparameters using Optuna.

**Parameters:**
- `data_path`: Path to data file
- `target_column`: Target variable name
- `n_trials`: Number of optimization trials (default: 50)
- `cv_folds`: Cross-validation folds (default: 5)

**Example:**
```python
result = await optimize_hyperparameters(
    data_path="./data/sample_pharma_sales.csv",
    n_trials=100,
    cv_folds=5
)
```

### 3. `generate_drivers_analysis`
Generate SHAP-based drivers analysis with visualizations.

**Parameters:**
- `data_path`: Path to data for analysis
- `use_optimized_model`: Use optimized model if available
- `top_n_features`: Number of top features to analyze

**Example:**
```python
result = await generate_drivers_analysis(
    data_path="./data/sample_pharma_sales.csv",
    top_n_features=20
)
```

### 4. `create_executive_report`
Generate comprehensive HTML report.

**Parameters:**
- `output_path`: Report output path
- `include_technical_appendix`: Include technical details

**Example:**
```python
result = await create_executive_report(
    output_path="./reports/pharma_sales_report.html",
    include_technical_appendix=True
)
```

## MCP Resources

### 1. `model://latest/metrics`
Access latest model performance metrics.

### 2. `model://latest/feature_importance`
Get feature importance rankings.

### 3. `analysis://shap/summary`
Retrieve SHAP analysis summary.

## MCP Prompts

### 1. `analyze_hcp_sales`
Comprehensive analysis workflow for HCP sales data.

### 2. `quick_analysis`
Quick drivers analysis without optimization.

## Data Format

### Required Columns
- `week_date`: Weekly date stamps
- `weekly_sales`: Target variable (HCP sales)
- `hcp_id`: Healthcare professional identifier
- `hcp_segment`: Prescriber classification

### Recommended Columns
- **Promotional**: `rep_visits`, `email_count`, `webinar_count`, `samples_distributed`
- **Managed Care**: `formulary_tier`, `prior_auth_required`, `copay_amount`
- **Patient Mix**: `new_patients`, `continuing_patients`, `total_patients`
- **Geographic**: `territory`, `urban_rural`
- **Competitive**: `competitor_spend`, `market_share`

## Usage Examples

### Complete Analysis Workflow
```python
# In Claude or another MCP client
1. Train baseline model
await train_xgboost_model(data_path="./data/sales.csv")

2. Optimize hyperparameters
await optimize_hyperparameters(data_path="./data/sales.csv", n_trials=100)

3. Generate drivers analysis
await generate_drivers_analysis(data_path="./data/sales.csv")

4. Create executive report
await create_executive_report(output_path="./report.html")
```

### Quick Analysis
```python
# Use the quick analysis prompt
await analyze_hcp_sales_prompt(data_path="./data/sales.csv")
```

## Output Examples

### Model Performance Metrics
```json
{
  "test": {
    "rmse": 1234.56,
    "mae": 987.65,
    "mape": 12.3,
    "r2": 0.85,
    "pct_within_10pct": 78.5
  }
}
```

### Top Drivers
```json
[
  {
    "feature": "rep_visits_ma3",
    "importance": 0.145,
    "category": "Promotional",
    "positive_pct": 82.3
  },
  {
    "feature": "formulary_tier_encoded",
    "importance": 0.132,
    "category": "Managed Care",
    "positive_pct": 71.5
  }
]
```

### Business Insights
```json
{
  "key_findings": [
    "Digital channels show 35% higher ROI than traditional",
    "High prescriber segment responds 2.5x to webinars"
  ],
  "recommendations": [
    "Increase digital engagement frequency by 20%",
    "Implement segment-specific promotional calendars"
  ]
}
```

## Architecture

```
pharma_drivers_mcp/
├── server.py                 # FastMCP server configuration
├── tools/
│   ├── train_model.py       # XGBoost training logic
│   ├── optimize.py          # Optuna optimization
│   └── analyze.py           # SHAP analysis
├── resources/
│   └── (MCP resources)      # Model metrics access
├── utils/
│   ├── data_processor.py    # Pharma data processing
│   ├── report_generator.py  # HTML report generation
│   └── sample_data_generator.py  # Test data creation
└── data/
    └── (sample datasets)
```

## Best Practices

### 1. Data Preparation
- Ensure weekly granularity for time series analysis
- Include at least 26 weeks for seasonal patterns
- Maintain consistent HCP identifiers across periods

### 2. Model Training
- Start with default parameters for baseline
- Use optimization for production models
- Monitor train/test gap to avoid overfitting

### 3. Interpretation
- Focus on top 10-15 drivers for actionability
- Consider feature interactions in recommendations
- Validate insights with domain expertise

### 4. Deployment
- Update models monthly or quarterly
- Monitor prediction accuracy over time
- Retrain when performance degrades >15%

## Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   pip install --upgrade xgboost shap optuna
   ```

2. **Memory Issues**
   - Reduce sample size for SHAP analysis
   - Use fewer trials for optimization
   - Process data in chunks

3. **MCP Connection**
   - Verify server.py path in config
   - Check Python environment activation
   - Review Claude Desktop logs

## Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new features
4. Submit pull request

## License

MIT License - See LICENSE file for details

## Support

For issues or questions:
- Create an issue in the repository
- Contact the analytics team
- Review documentation at `/docs`

## Acknowledgments

- Built with FastMCP framework
- Powered by XGBoost and SHAP
- Optimized with Optuna

---

**Version:** 1.0.0  
**Last Updated:** 2024  
**Maintainer:** Pharmaceutical Analytics Team