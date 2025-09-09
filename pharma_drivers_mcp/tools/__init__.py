"""MCP tools for pharmaceutical sales analysis"""

from .train_model import train_pharma_xgboost
from .optimize import optimize_xgboost_params
from .analyze import generate_shap_analysis

__all__ = [
    "train_pharma_xgboost",
    "optimize_xgboost_params",
    "generate_shap_analysis"
]