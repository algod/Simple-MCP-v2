"""
Pharmaceutical Sales Drivers Analysis MCP Server
Provides XGBoost-based drivers analysis for HCP sales data
"""

import json
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from mcp.server.fastmcp import FastMCP

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP("pharma_drivers")
mcp.description = "Pharmaceutical sales drivers analysis using XGBoost and SHAP"

# Global storage for model results
MODEL_STORAGE = {
    "latest_model": None,
    "latest_metrics": None,
    "latest_shap_values": None,
    "feature_importance": None,
    "optimization_history": []
}

@mcp.tool
async def train_xgboost_model(
    data_path: str,
    target_column: str = "weekly_sales",
    test_size: float = 0.2,
    random_state: int = 42
) -> Dict[str, Any]:
    """
    Train XGBoost model for pharmaceutical sales drivers analysis.
    
    Args:
        data_path: Path to CSV/Parquet file with HCP sales data
        target_column: Name of target variable column
        test_size: Proportion of data for testing
        random_state: Random seed for reproducibility
    
    Returns:
        Training results including metrics and feature importance
    """
    from tools.train_model import train_pharma_xgboost
    
    try:
        results = await train_pharma_xgboost(
            data_path=data_path,
            target_column=target_column,
            test_size=test_size,
            random_state=random_state
        )
        
        # Store results globally
        MODEL_STORAGE["latest_model"] = results.get("model")
        MODEL_STORAGE["latest_metrics"] = results.get("metrics")
        MODEL_STORAGE["feature_importance"] = results.get("feature_importance")
        
        return {
            "status": "success",
            "metrics": results.get("metrics"),
            "feature_importance": results.get("feature_importance")[:10],  # Top 10 features
            "message": "Model trained successfully"
        }
    except Exception as e:
        logger.error(f"Error training model: {e}")
        return {
            "status": "error",
            "message": str(e)
        }

@mcp.tool
async def optimize_hyperparameters(
    data_path: str,
    target_column: str = "weekly_sales",
    n_trials: int = 50,
    cv_folds: int = 5
) -> Dict[str, Any]:
    """
    Optimize XGBoost hyperparameters using Optuna Bayesian optimization.
    
    Args:
        data_path: Path to CSV/Parquet file with HCP sales data
        target_column: Name of target variable column
        n_trials: Number of optimization trials
        cv_folds: Number of cross-validation folds
    
    Returns:
        Best parameters and optimization history
    """
    from tools.optimize import optimize_xgboost_params
    
    try:
        results = await optimize_xgboost_params(
            data_path=data_path,
            target_column=target_column,
            n_trials=n_trials,
            cv_folds=cv_folds
        )
        
        # Store optimization results
        MODEL_STORAGE["optimization_history"].append(results)
        MODEL_STORAGE["latest_model"] = results.get("best_model")
        MODEL_STORAGE["latest_metrics"] = results.get("best_metrics")
        
        return {
            "status": "success",
            "best_params": results.get("best_params"),
            "best_score": results.get("best_score"),
            "optimization_history": results.get("history_summary"),
            "message": f"Optimization completed with {n_trials} trials"
        }
    except Exception as e:
        logger.error(f"Error optimizing hyperparameters: {e}")
        return {
            "status": "error",
            "message": str(e)
        }

@mcp.tool
async def generate_drivers_analysis(
    data_path: str,
    use_optimized_model: bool = True,
    top_n_features: int = 20
) -> Dict[str, Any]:
    """
    Generate SHAP-based drivers analysis for pharmaceutical sales.
    
    Args:
        data_path: Path to data for SHAP analysis
        use_optimized_model: Use the optimized model if available
        top_n_features: Number of top features to analyze
    
    Returns:
        SHAP analysis results including feature importance and visualizations
    """
    from tools.analyze import generate_shap_analysis
    
    try:
        model = MODEL_STORAGE.get("latest_model")
        if not model:
            return {
                "status": "error",
                "message": "No trained model available. Please train a model first."
            }
        
        results = await generate_shap_analysis(
            model=model,
            data_path=data_path,
            top_n_features=top_n_features
        )
        
        # Store SHAP results
        MODEL_STORAGE["latest_shap_values"] = results.get("shap_values")
        
        return {
            "status": "success",
            "top_drivers": results.get("top_drivers"),
            "visualizations": results.get("visualization_paths"),
            "insights": results.get("business_insights"),
            "message": "Drivers analysis completed successfully"
        }
    except Exception as e:
        logger.error(f"Error generating drivers analysis: {e}")
        return {
            "status": "error",
            "message": str(e)
        }

@mcp.tool
async def create_executive_report(
    output_path: str = "./pharma_sales_report.html",
    include_technical_appendix: bool = True
) -> Dict[str, Any]:
    """
    Create comprehensive executive report with model performance and insights.
    
    Args:
        output_path: Path for the generated report
        include_technical_appendix: Whether to include technical details
    
    Returns:
        Report generation status and file path
    """
    from utils.report_generator import generate_executive_report
    
    try:
        if not MODEL_STORAGE.get("latest_metrics"):
            return {
                "status": "error",
                "message": "No model results available for report generation"
            }
        
        report_path = await generate_executive_report(
            metrics=MODEL_STORAGE["latest_metrics"],
            feature_importance=MODEL_STORAGE["feature_importance"],
            shap_values=MODEL_STORAGE["latest_shap_values"],
            output_path=output_path,
            include_technical=include_technical_appendix
        )
        
        return {
            "status": "success",
            "report_path": report_path,
            "message": f"Executive report generated at {report_path}"
        }
    except Exception as e:
        logger.error(f"Error creating report: {e}")
        return {
            "status": "error",
            "message": str(e)
        }

@mcp.resource("model://latest/metrics")
async def get_model_metrics() -> str:
    """Provide latest model performance metrics."""
    metrics = MODEL_STORAGE.get("latest_metrics", {})
    return json.dumps(metrics, indent=2)

@mcp.resource("model://latest/feature_importance")
async def get_feature_importance() -> str:
    """Provide feature importance ranking from latest model."""
    importance = MODEL_STORAGE.get("feature_importance", [])
    return json.dumps(importance, indent=2)

@mcp.resource("analysis://shap/summary")
async def get_shap_summary() -> str:
    """Provide SHAP analysis summary."""
    if MODEL_STORAGE.get("latest_shap_values"):
        return json.dumps({
            "status": "available",
            "top_5_drivers": MODEL_STORAGE.get("feature_importance", [])[:5],
            "analysis_timestamp": "latest"
        }, indent=2)
    return json.dumps({"status": "not_available", "message": "Run SHAP analysis first"})

@mcp.prompt(
    name="analyze_hcp_sales",
    description="Comprehensive prompt for analyzing HCP sales drivers",
    arguments=[
        {"name": "data_path", "description": "Path to HCP sales data", "required": True}
    ]
)
async def analyze_hcp_sales_prompt(data_path: str) -> str:
    """Generate analysis prompt for HCP sales data."""
    return f"""
    Please analyze the pharmaceutical HCP sales data at {data_path} by:
    
    1. First, train an XGBoost model using the train_xgboost_model tool
    2. Optimize hyperparameters using the optimize_hyperparameters tool with 50 trials
    3. Generate comprehensive drivers analysis using generate_drivers_analysis tool
    4. Create an executive report using create_executive_report tool
    
    Focus on identifying:
    - Key promotional drivers (digital vs in-person)
    - HCP segment-specific patterns
    - Optimal resource allocation recommendations
    - Seasonal and temporal effects
    
    Provide actionable insights for the marketing mix team.
    """

@mcp.prompt(
    name="quick_analysis",
    description="Quick drivers analysis without optimization",
    arguments=[
        {"name": "data_path", "description": "Path to HCP sales data", "required": True}
    ]
)
async def quick_analysis_prompt(data_path: str) -> str:
    """Generate prompt for quick analysis."""
    return f"""
    Perform a quick drivers analysis on {data_path}:
    
    1. Train XGBoost model with default parameters
    2. Generate SHAP analysis for top 10 drivers
    3. Provide immediate actionable insights
    
    Skip optimization for faster results.
    """

if __name__ == "__main__":
    import asyncio
    # Run the server
    asyncio.run(mcp.run())