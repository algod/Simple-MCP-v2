#!/usr/bin/env python3
"""
Real ML JSON-RPC wrapper for pharma_drivers MCP server
Provides actual XGBoost, Optuna, and SHAP analysis
"""

import sys
import json
import asyncio
import logging
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Import the real ML tools
from tools.train_model import train_pharma_xgboost
from tools.optimize import optimize_xgboost_params
from tools.analyze import generate_shap_analysis
from utils.report_generator import generate_executive_report

# Configure logging to stderr (stdout is for JSON-RPC)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger(__name__)

# Global storage for model results
MODEL_STORAGE = {
    "latest_model": None,
    "latest_metrics": None,
    "latest_shap_values": None,
    "feature_importance": None,
    "optimization_history": []
}


class RealMLServer:
    """Real ML JSON-RPC 2.0 server for pharma tools"""
    
    def __init__(self):
        self.methods = {
            'tools/list': self.handle_tools_list,
            'tools/call': self.handle_tools_call,
            'resources/list': self.handle_resources_list,
            'resources/read': self.handle_resources_read,
            'initialize': self.handle_initialize
        }
        
        self.tools = {
            'train_xgboost_model': train_pharma_xgboost,
            'optimize_hyperparameters': optimize_xgboost_params,
            'generate_drivers_analysis': self.handle_shap_analysis,
            'create_executive_report': self.handle_report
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
                "name": "pharma_drivers_mcp_real",
                "version": "1.0.0"
            }
        }
    
    async def handle_tools_list(self, params):
        """List available tools"""
        return {
            "tools": [
                {
                    "name": "train_xgboost_model",
                    "description": "Train real XGBoost model for pharmaceutical sales drivers analysis",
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
                            },
                            "test_size": {
                                "type": "number",
                                "default": 0.2,
                                "description": "Proportion of data for testing"
                            },
                            "random_state": {
                                "type": "integer",
                                "default": 42,
                                "description": "Random seed for reproducibility"
                            }
                        },
                        "required": ["data_path"]
                    }
                },
                {
                    "name": "optimize_hyperparameters",
                    "description": "Optimize XGBoost hyperparameters using Optuna Bayesian optimization",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "data_path": {
                                "type": "string",
                                "description": "Path to CSV/Parquet file"
                            },
                            "target_column": {
                                "type": "string",
                                "default": "weekly_sales"
                            },
                            "n_trials": {
                                "type": "integer",
                                "default": 50,
                                "description": "Number of optimization trials"
                            },
                            "cv_folds": {
                                "type": "integer",
                                "default": 5,
                                "description": "Number of cross-validation folds"
                            }
                        },
                        "required": ["data_path"]
                    }
                },
                {
                    "name": "generate_drivers_analysis",
                    "description": "Generate real SHAP-based drivers analysis for pharmaceutical sales",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "data_path": {
                                "type": "string",
                                "description": "Path to data for SHAP analysis"
                            },
                            "use_optimized_model": {
                                "type": "boolean",
                                "default": True
                            },
                            "top_n_features": {
                                "type": "integer",
                                "default": 20
                            }
                        },
                        "required": ["data_path"]
                    }
                },
                {
                    "name": "create_executive_report",
                    "description": "Create comprehensive executive report with real model performance and insights",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "output_path": {
                                "type": "string",
                                "default": "./pharma_sales_report.html"
                            },
                            "include_technical_appendix": {
                                "type": "boolean",
                                "default": True
                            }
                        },
                        "required": []
                    }
                }
            ]
        }
    
    async def handle_tools_call(self, params):
        """Execute a real ML tool"""
        tool_name = params.get('name')
        arguments = params.get('arguments', {})
        
        if tool_name not in self.tools:
            raise ValueError(f"Unknown tool: {tool_name}")
        
        logger.info(f"Calling real ML tool: {tool_name} with args: {arguments}")
        
        try:
            # Call the real ML tool
            tool_func = self.tools[tool_name]
            
            if tool_name in ['train_xgboost_model', 'optimize_hyperparameters']:
                # These are async functions
                result = await tool_func(**arguments)
            else:
                # Handle SHAP and report specially
                result = await tool_func(arguments)
            
            # Store results for later use
            if tool_name == 'train_xgboost_model':
                MODEL_STORAGE["latest_model"] = result.get('model')
                MODEL_STORAGE["latest_metrics"] = result.get('metrics')
                MODEL_STORAGE["feature_importance"] = result.get('feature_importance')
            elif tool_name == 'optimize_hyperparameters':
                MODEL_STORAGE["latest_model"] = result.get('best_model')
                MODEL_STORAGE["latest_metrics"] = result.get('best_metrics')
            elif tool_name == 'generate_drivers_analysis':
                MODEL_STORAGE["latest_shap_values"] = result.get('shap_values')
            
            # Format result for JSON-RPC
            if isinstance(result, dict):
                # Remove non-serializable objects
                clean_result = self.clean_for_json(result)
                return {"content": [{"type": "text", "text": json.dumps(clean_result, indent=2)}]}
            else:
                return {"content": [{"type": "text", "text": str(result)}]}
                
        except FileNotFoundError as e:
            logger.error(f"File not found error: {e}")
            error_msg = f"Data file not found: {str(e)}. Please ensure the CSV file is uploaded correctly."
            raise RuntimeError(error_msg) from e
        except Exception as e:
            logger.error(f"Real ML tool execution error: {e}", exc_info=True)
            error_msg = f"Tool '{tool_name}' failed: {str(e)}"
            if "eval_metric" in str(e):
                error_msg += " (XGBoost API compatibility issue - please update the code)"
            elif "no trained model" in str(e).lower():
                error_msg = "No trained model available. Please train a model first before running this analysis."
            elif "data_path" in str(e):
                error_msg = "Invalid or missing data path. Please upload a CSV file first."
            raise RuntimeError(error_msg) from e
    
    def clean_for_json(self, obj):
        """Remove non-serializable objects from result"""
        if isinstance(obj, dict):
            clean = {}
            for k, v in obj.items():
                if k in ['model', 'best_model']:  # Skip model objects
                    continue
                elif isinstance(v, (list, tuple)):
                    clean[k] = [self.clean_for_json(item) for item in v]
                elif isinstance(v, dict):
                    clean[k] = self.clean_for_json(v)
                elif hasattr(v, 'tolist'):  # numpy arrays
                    clean[k] = v.tolist()
                elif hasattr(v, '__dict__'):  # objects
                    continue
                else:
                    clean[k] = v
            return clean
        elif isinstance(obj, (list, tuple)):
            return [self.clean_for_json(item) for item in obj]
        elif hasattr(obj, 'tolist'):
            return obj.tolist()
        else:
            return obj
    
    async def handle_shap_analysis(self, arguments):
        """Handle SHAP analysis with stored model"""
        model = MODEL_STORAGE.get("latest_model")
        if not model:
            raise ValueError("No trained model available. Please train a model first.")
        
        data_path = arguments.get('data_path')
        top_n_features = arguments.get('top_n_features', 20)
        
        result = await generate_shap_analysis(
            model=model,
            data_path=data_path,
            top_n_features=top_n_features,
            sample_size=1000  # Limit sample size for performance
        )
        
        MODEL_STORAGE["latest_shap_values"] = result.get('shap_values')
        return result
    
    async def handle_report(self, arguments):
        """Handle report generation with stored results"""
        metrics = MODEL_STORAGE.get("latest_metrics")
        feature_importance = MODEL_STORAGE.get("feature_importance")
        
        if not metrics:
            raise ValueError("No model results available for report generation")
        
        output_path = arguments.get('output_path', './pharma_sales_report.html')
        include_technical = arguments.get('include_technical_appendix', True)
        
        report_path = await generate_executive_report(
            metrics=metrics,
            feature_importance=feature_importance,
            shap_values=None,  # Skip SHAP values for simplicity
            output_path=output_path,
            include_technical=include_technical
        )
        
        return {
            "status": "success",
            "report_path": report_path,
            "message": f"Real executive report generated at {report_path}"
        }
    
    async def handle_resources_list(self, params):
        """List available resources"""
        return {
            "resources": [
                {
                    "uri": "model://latest/metrics",
                    "name": "Latest Model Metrics",
                    "description": "Real performance metrics from the latest trained model",
                    "mimeType": "application/json"
                },
                {
                    "uri": "model://latest/feature_importance",
                    "name": "Feature Importance",
                    "description": "Real feature importance ranking from latest model",
                    "mimeType": "application/json"
                },
                {
                    "uri": "analysis://shap/summary",
                    "name": "SHAP Analysis Summary",
                    "description": "Summary of real SHAP-based drivers analysis",
                    "mimeType": "application/json"
                }
            ]
        }
    
    async def handle_resources_read(self, params):
        """Read a resource"""
        uri = params.get('uri')
        
        if uri == 'model://latest/metrics':
            content = json.dumps(MODEL_STORAGE.get("latest_metrics", {}), indent=2)
        elif uri == 'model://latest/feature_importance':
            importance = MODEL_STORAGE.get("feature_importance", [])
            if importance and isinstance(importance[0], tuple):
                # Convert tuples to dict for JSON
                importance = [{"feature": f, "importance": i} for f, i in importance[:20]]
            content = json.dumps(importance, indent=2)
        elif uri == 'analysis://shap/summary':
            if MODEL_STORAGE.get("latest_shap_values") is not None:
                content = json.dumps({
                    "status": "available",
                    "top_5_drivers": MODEL_STORAGE.get("feature_importance", [])[:5],
                    "analysis_timestamp": "latest"
                }, indent=2)
            else:
                content = json.dumps({"status": "not_available", "message": "Run SHAP analysis first"})
        else:
            content = "{}"
        
        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": "application/json",
                    "text": content
                }
            ]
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
            logger.error(f"Error processing request: {e}", exc_info=True)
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
        """Main server loop - read from stdin, write to stdout"""
        logger.info("Real ML Pharma Drivers MCP Server started")
        
        # Send initialization message
        sys.stdout.write(json.dumps({
            "jsonrpc": "2.0",
            "method": "initialized",
            "params": {
                "serverInfo": {
                    "name": "pharma_drivers_mcp_real",
                    "version": "1.0.0"
                }
            }
        }) + "\n")
        sys.stdout.flush()
        
        while True:
            try:
                # Read line from stdin
                line = sys.stdin.readline()
                if not line:
                    break
                
                line = line.strip()
                if not line:
                    continue
                
                # Parse JSON-RPC request
                try:
                    request = json.loads(line)
                    logger.info(f"Received request: {request.get('method')}")
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON: {e}")
                    continue
                
                # Process request
                response = await self.process_request(request)
                
                # Send response
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
                
            except KeyboardInterrupt:
                logger.info("Server interrupted by user")
                break
            except Exception as e:
                logger.error(f"Unexpected error: {e}", exc_info=True)
                continue
        
        logger.info("Server shutting down")


async def main():
    """Main entry point"""
    server = RealMLServer()
    await server.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)