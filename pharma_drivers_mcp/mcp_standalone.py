#!/usr/bin/env python3
"""
Standalone JSON-RPC wrapper for pharma_drivers MCP server
Works without requiring the MCP package
"""

import sys
import json
import asyncio
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Configure logging to stderr (stdout is for JSON-RPC)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger(__name__)

# Global storage for model results (simplified)
MODEL_STORAGE = {
    "latest_model": None,
    "latest_metrics": None,
    "latest_shap_values": None,
    "feature_importance": None,
    "optimization_history": []
}


class JSONRPCServer:
    """Standalone JSON-RPC 2.0 server for pharma tools"""
    
    def __init__(self):
        self.methods = {
            'tools/list': self.handle_tools_list,
            'tools/call': self.handle_tools_call,
            'resources/list': self.handle_resources_list,
            'resources/read': self.handle_resources_read,
            'initialize': self.handle_initialize
        }
    
    async def handle_initialize(self, params):
        """Handle initialization request"""
        return {
            "protocolVersion": "0.1.0",
            "capabilities": {
                "tools": True,
                "resources": True,
                "prompts": False
            },
            "serverInfo": {
                "name": "pharma_drivers_mcp",
                "version": "1.0.0"
            }
        }
    
    async def handle_tools_list(self, params):
        """List available tools"""
        return {
            "tools": [
                {
                    "name": "train_xgboost_model",
                    "description": "Train XGBoost model for pharmaceutical sales drivers analysis",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "data_path": {
                                "type": "string",
                                "description": "Path to CSV/Parquet file with HCP sales data"
                            },
                            "target_column": {
                                "type": "string",
                                "default": "weekly_sales",
                                "description": "Name of target variable column"
                            }
                        },
                        "required": ["data_path"]
                    }
                },
                {
                    "name": "optimize_hyperparameters",
                    "description": "Optimize XGBoost hyperparameters (simulated)",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "data_path": {"type": "string"},
                            "n_trials": {"type": "integer", "default": 50}
                        },
                        "required": ["data_path"]
                    }
                },
                {
                    "name": "generate_drivers_analysis",
                    "description": "Generate SHAP-based drivers analysis (simulated)",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "data_path": {"type": "string"},
                            "top_n_features": {"type": "integer", "default": 20}
                        },
                        "required": ["data_path"]
                    }
                },
                {
                    "name": "create_executive_report",
                    "description": "Create executive report",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "output_path": {"type": "string"}
                        }
                    }
                }
            ]
        }
    
    async def handle_tools_call(self, params):
        """Execute a tool (simplified implementation)"""
        tool_name = params.get('name')
        arguments = params.get('arguments', {})
        
        logger.info(f"Calling tool: {tool_name} with args: {arguments}")
        
        try:
            if tool_name == 'train_xgboost_model':
                # Simulate training
                result = await self.simulate_training(arguments)
            elif tool_name == 'optimize_hyperparameters':
                # Simulate optimization
                result = await self.simulate_optimization(arguments)
            elif tool_name == 'generate_drivers_analysis':
                # Simulate analysis
                result = await self.simulate_analysis(arguments)
            elif tool_name == 'create_executive_report':
                # Simulate report
                result = await self.simulate_report(arguments)
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
            
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        except Exception as e:
            logger.error(f"Tool execution error: {e}")
            raise
    
    async def simulate_training(self, args):
        """Simulate XGBoost training"""
        import random
        
        # Store mock metrics
        metrics = {
            "status": "success",
            "metrics": {
                "train": {
                    "rmse": random.uniform(1000, 1500),
                    "mae": random.uniform(800, 1200),
                    "mape": random.uniform(8, 15),
                    "r2": random.uniform(0.7, 0.9)
                },
                "test": {
                    "rmse": random.uniform(1200, 1800),
                    "mae": random.uniform(900, 1400),
                    "mape": random.uniform(10, 18),
                    "r2": random.uniform(0.65, 0.85),
                    "pct_within_10pct": random.uniform(65, 85),
                    "pct_within_20pct": random.uniform(80, 95)
                }
            },
            "feature_importance": [
                ("rep_visits_ma3", 0.145),
                ("email_count_lag1", 0.132),
                ("formulary_tier_encoded", 0.128),
                ("digital_impressions_ma6", 0.115),
                ("segment_High_Prescriber", 0.098),
                ("webinar_count", 0.087),
                ("samples_distributed", 0.076),
                ("market_share", 0.065),
                ("patient_age_avg", 0.054),
                ("territory_1", 0.045)
            ],
            "message": "Model trained successfully (simulated)"
        }
        
        MODEL_STORAGE["latest_metrics"] = metrics["metrics"]
        MODEL_STORAGE["feature_importance"] = metrics["feature_importance"]
        
        return metrics
    
    async def simulate_optimization(self, args):
        """Simulate hyperparameter optimization"""
        return {
            "status": "success",
            "best_params": {
                "n_estimators": 350,
                "max_depth": 7,
                "learning_rate": 0.045,
                "min_child_weight": 8,
                "subsample": 0.85,
                "colsample_bytree": 0.75
            },
            "best_score": 1156.78,
            "improvement": "12.5%",
            "message": "Optimization completed (simulated)"
        }
    
    async def simulate_analysis(self, args):
        """Simulate SHAP analysis"""
        return {
            "status": "success",
            "top_drivers": [
                {"feature": "rep_visits_ma3", "importance": 0.145, "category": "Promotional"},
                {"feature": "email_count_lag1", "importance": 0.132, "category": "Promotional"},
                {"feature": "formulary_tier", "importance": 0.128, "category": "Managed Care"},
                {"feature": "digital_impressions", "importance": 0.115, "category": "Promotional"},
                {"feature": "hcp_segment", "importance": 0.098, "category": "HCP Segment"}
            ],
            "business_insights": {
                "key_findings": [
                    "Rep visits show 3x higher impact when combined with digital touchpoints",
                    "Tier 1 formulary placement drives 35% higher sales",
                    "High prescriber segment responds 2.5x better to webinars"
                ],
                "recommendations": [
                    "Increase omnichannel engagement for high-value HCPs",
                    "Focus on formulary positioning improvements",
                    "Implement segment-specific promotional strategies"
                ]
            },
            "message": "SHAP analysis completed (simulated)"
        }
    
    async def simulate_report(self, args):
        """Simulate report generation"""
        output_path = args.get('output_path', './report.html')
        
        # Create a simple HTML report
        html_content = """
        <html>
        <head>
            <title>Pharmaceutical Sales Drivers Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                h1 { color: #667eea; }
                .metric { background: #f8f9fa; padding: 20px; margin: 20px 0; border-radius: 8px; }
                .metric-value { font-size: 2em; color: #667eea; font-weight: bold; }
            </style>
        </head>
        <body>
            <h1>Executive Summary - Pharmaceutical Sales Drivers Analysis</h1>
            <div class="metric">
                <h2>Model Performance</h2>
                <p class="metric-value">R² = 0.78</p>
                <p>The model explains 78% of variance in HCP sales</p>
            </div>
            <div class="metric">
                <h2>Top Driver</h2>
                <p class="metric-value">Rep Visits (Moving Average)</p>
                <p>14.5% importance score - highest impact on sales</p>
            </div>
            <div class="metric">
                <h2>Key Insight</h2>
                <p>Omnichannel engagement (combining rep visits with digital) shows 3x higher effectiveness</p>
            </div>
            <p><em>Report generated (simulated) - Full implementation requires Python packages</em></p>
        </body>
        </html>
        """
        
        # Save the report
        with open(output_path, 'w') as f:
            f.write(html_content)
        
        return {
            "status": "success",
            "report_path": output_path,
            "message": "Executive report generated (simulated)"
        }
    
    async def handle_resources_list(self, params):
        """List available resources"""
        return {
            "resources": [
                {
                    "uri": "model://latest/metrics",
                    "name": "Latest Model Metrics",
                    "mimeType": "application/json"
                }
            ]
        }
    
    async def handle_resources_read(self, params):
        """Read a resource"""
        uri = params.get('uri')
        
        if uri == 'model://latest/metrics':
            content = json.dumps(MODEL_STORAGE.get("latest_metrics", {}))
        else:
            content = "{}"
        
        return {
            "contents": [{
                "uri": uri,
                "mimeType": "application/json",
                "text": content
            }]
        }
    
    async def process_request(self, request):
        """Process a JSON-RPC request"""
        method = request.get('method')
        params = request.get('params', {})
        request_id = request.get('id')
        
        try:
            if method not in self.methods:
                raise ValueError(f"Unknown method: {method}")
            
            handler = self.methods[method]
            result = await handler(params)
            
            response = {
                "jsonrpc": "2.0",
                "result": result,
                "id": request_id
            }
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            response = {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32603,
                    "message": str(e)
                },
                "id": request_id
            }
        
        return response
    
    async def run(self):
        """Main server loop"""
        logger.info("Pharma MCP Server started (standalone mode)")
        
        # Send initialization
        sys.stdout.write(json.dumps({
            "jsonrpc": "2.0",
            "method": "initialized",
            "params": {
                "serverInfo": {
                    "name": "pharma_drivers_mcp",
                    "version": "1.0.0"
                }
            }
        }) + "\n")
        sys.stdout.flush()
        
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                
                line = line.strip()
                if not line:
                    continue
                
                try:
                    request = json.loads(line)
                    logger.info(f"Received: {request.get('method')}")
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON: {e}")
                    continue
                
                response = await self.process_request(request)
                
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Error: {e}")
                continue
        
        logger.info("Server shutting down")


async def main():
    server = JSONRPCServer()
    await server.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)