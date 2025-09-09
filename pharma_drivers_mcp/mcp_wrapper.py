#!/usr/bin/env python3
"""
JSON-RPC wrapper for pharma_drivers MCP server
Handles stdin/stdout communication for integration with Node.js bridge
"""

import sys
import json
import asyncio
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Import MCP server components
from server import (
    train_xgboost_model,
    optimize_hyperparameters,
    generate_drivers_analysis,
    create_executive_report,
    get_model_metrics,
    get_feature_importance,
    get_shap_summary,
    MODEL_STORAGE
)

# Configure logging to stderr (stdout is for JSON-RPC)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger(__name__)


class JSONRPCServer:
    """JSON-RPC 2.0 server for MCP tools"""
    
    def __init__(self):
        self.methods = {
            'tools/list': self.handle_tools_list,
            'tools/call': self.handle_tools_call,
            'resources/list': self.handle_resources_list,
            'resources/read': self.handle_resources_read,
            'initialize': self.handle_initialize
        }
        
        self.tools = {
            'train_xgboost_model': train_xgboost_model,
            'optimize_hyperparameters': optimize_hyperparameters,
            'generate_drivers_analysis': generate_drivers_analysis,
            'create_executive_report': create_executive_report
        }
        
        self.resources = {
            'model://latest/metrics': get_model_metrics,
            'model://latest/feature_importance': get_feature_importance,
            'analysis://shap/summary': get_shap_summary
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
                    "description": "Generate SHAP-based drivers analysis for pharmaceutical sales",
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
                    "description": "Create comprehensive executive report with model performance and insights",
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
        """Execute a tool"""
        tool_name = params.get('name')
        arguments = params.get('arguments', {})
        
        if tool_name not in self.tools:
            raise ValueError(f"Unknown tool: {tool_name}")
        
        logger.info(f"Calling tool: {tool_name} with args: {arguments}")
        
        try:
            # Call the tool
            tool_func = self.tools[tool_name]
            result = await tool_func(**arguments)
            
            # Format result
            if isinstance(result, dict):
                return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
            else:
                return {"content": [{"type": "text", "text": str(result)}]}
        except Exception as e:
            logger.error(f"Tool execution error: {e}")
            raise
    
    async def handle_resources_list(self, params):
        """List available resources"""
        return {
            "resources": [
                {
                    "uri": "model://latest/metrics",
                    "name": "Latest Model Metrics",
                    "description": "Performance metrics from the latest trained model",
                    "mimeType": "application/json"
                },
                {
                    "uri": "model://latest/feature_importance",
                    "name": "Feature Importance",
                    "description": "Feature importance ranking from latest model",
                    "mimeType": "application/json"
                },
                {
                    "uri": "analysis://shap/summary",
                    "name": "SHAP Analysis Summary",
                    "description": "Summary of SHAP-based drivers analysis",
                    "mimeType": "application/json"
                }
            ]
        }
    
    async def handle_resources_read(self, params):
        """Read a resource"""
        uri = params.get('uri')
        
        if uri not in self.resources:
            raise ValueError(f"Unknown resource: {uri}")
        
        resource_func = self.resources[uri]
        content = await resource_func()
        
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
        """Main server loop - read from stdin, write to stdout"""
        logger.info("Pharma Drivers MCP Server started (JSON-RPC mode)")
        
        # Send initialization message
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
                logger.error(f"Unexpected error: {e}")
                continue
        
        logger.info("Server shutting down")


async def main():
    """Main entry point"""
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