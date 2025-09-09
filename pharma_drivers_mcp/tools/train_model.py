"""
XGBoost training tool for pharmaceutical sales drivers analysis
"""

import xgboost as xgb
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Tuple
import logging
import json
import asyncio
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.data_processor import PharmaDataProcessor

logger = logging.getLogger(__name__)


async def train_pharma_xgboost(
    data_path: str,
    target_column: str = "weekly_sales",
    test_size: float = 0.2,
    random_state: int = 42,
    **xgb_params
) -> Dict[str, Any]:
    """
    Train XGBoost model for pharmaceutical sales prediction.
    
    Args:
        data_path: Path to the data file
        target_column: Name of target variable
        test_size: Test set proportion
        random_state: Random seed
        **xgb_params: Additional XGBoost parameters
    
    Returns:
        Dictionary with model, metrics, and feature importance
    """
    
    try:
        # Initialize data processor
        processor = PharmaDataProcessor()
        
        # Load and process data
        logger.info(f"Loading data from {data_path}")
        df = processor.load_data(data_path)
        
        # Create pharmaceutical-specific features
        logger.info("Creating pharmaceutical features")
        df = processor.create_pharma_features(df)
        
        # Handle missing values
        df = processor.handle_missing_values(df)
        
        # Prepare for modeling
        logger.info("Preparing data for modeling")
        X_train, X_test, y_train, y_test = processor.prepare_for_modeling(
            df, target_column, test_size, time_based_split=True
        )
        
        # Default XGBoost parameters optimized for pharmaceutical sales
        default_params = {
            'objective': 'reg:squarederror',
            'max_depth': 6,
            'learning_rate': 0.05,
            'n_estimators': 300,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 5,
            'gamma': 0.1,
            'reg_alpha': 0.1,
            'reg_lambda': 1.0,
            'random_state': random_state,
            'n_jobs': -1,
            'verbosity': 0,
            'early_stopping_rounds': 50,
            'eval_metric': 'rmse'
        }
        
        # Update with any provided parameters
        default_params.update(xgb_params)
        
        # Train model
        logger.info("Training XGBoost model")
        model = xgb.XGBRegressor(**default_params)
        
        # Fit with evaluation set
        eval_set = [(X_test, y_test)]
        model.fit(
            X_train, y_train,
            eval_set=eval_set,
            verbose=False
        )
        
        # Make predictions
        y_pred_train = model.predict(X_train)
        y_pred_test = model.predict(X_test)
        
        # Calculate metrics
        logger.info("Calculating performance metrics")
        train_metrics = processor.calculate_business_metrics(
            y_train.values, y_pred_train
        )
        test_metrics = processor.calculate_business_metrics(
            y_test.values, y_pred_test
        )
        
        # Get feature importance
        feature_importance = get_feature_importance(model, processor.feature_columns)
        
        # Create feature category analysis
        feature_metadata = processor.create_feature_metadata()
        category_importance = analyze_category_importance(
            feature_importance, feature_metadata
        )
        
        # Prepare results
        results = {
            'model': model,
            'metrics': {
                'train': train_metrics,
                'test': test_metrics,
                'best_iteration': model.best_iteration if hasattr(model, 'best_iteration') else None
            },
            'feature_importance': feature_importance,
            'category_importance': category_importance,
            'model_params': default_params,
            'data_shape': {
                'n_samples_train': len(X_train),
                'n_samples_test': len(X_test),
                'n_features': len(processor.feature_columns)
            }
        }
        
        logger.info(f"Model training completed. Test RMSE: {test_metrics['rmse']:.2f}")
        
        return results
        
    except Exception as e:
        logger.error(f"Error in training: {e}")
        raise


def get_feature_importance(
    model: xgb.XGBRegressor,
    feature_names: list,
    importance_type: str = 'gain'
) -> list:
    """
    Get feature importance from XGBoost model.
    
    Args:
        model: Trained XGBoost model
        feature_names: List of feature names
        importance_type: Type of importance ('gain', 'weight', 'cover')
    
    Returns:
        List of tuples (feature_name, importance_score)
    """
    
    importance_dict = model.get_booster().get_score(importance_type=importance_type)
    
    # Map to feature names
    importance_list = []
    for i, feature in enumerate(feature_names):
        feature_key = f'f{i}'
        if feature_key in importance_dict:
            importance_list.append((feature, importance_dict[feature_key]))
        else:
            importance_list.append((feature, 0))
    
    # Sort by importance
    importance_list.sort(key=lambda x: x[1], reverse=True)
    
    return importance_list


def analyze_category_importance(
    feature_importance: list,
    feature_metadata: Dict[str, list]
) -> Dict[str, float]:
    """
    Analyze importance by feature category.
    
    Args:
        feature_importance: List of (feature, importance) tuples
        feature_metadata: Dictionary mapping categories to features
    
    Returns:
        Dictionary with category-level importance scores
    """
    
    # Create importance lookup
    importance_dict = dict(feature_importance)
    
    # Calculate category importance
    category_scores = {}
    
    for category, features in feature_metadata.items():
        if features:
            scores = [importance_dict.get(f, 0) for f in features]
            category_scores[category] = {
                'total_importance': sum(scores),
                'avg_importance': np.mean(scores),
                'max_importance': max(scores),
                'n_features': len(features),
                'top_feature': features[np.argmax(scores)] if scores else None
            }
    
    # Sort by total importance
    sorted_categories = sorted(
        category_scores.items(),
        key=lambda x: x[1]['total_importance'],
        reverse=True
    )
    
    return dict(sorted_categories)


async def perform_cross_validation(
    X: pd.DataFrame,
    y: pd.Series,
    n_folds: int = 5,
    model_params: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Perform time series cross-validation.
    
    Args:
        X: Feature matrix
        y: Target variable
        n_folds: Number of CV folds
        model_params: XGBoost parameters
    
    Returns:
        Cross-validation results
    """
    
    from sklearn.model_selection import TimeSeriesSplit
    from sklearn.metrics import mean_squared_error
    
    tscv = TimeSeriesSplit(n_splits=n_folds)
    cv_scores = []
    
    if model_params is None:
        model_params = {
            'objective': 'reg:squarederror',
            'max_depth': 6,
            'learning_rate': 0.05,
            'n_estimators': 200
        }
    
    for train_idx, val_idx in tscv.split(X):
        X_train_cv, X_val_cv = X.iloc[train_idx], X.iloc[val_idx]
        y_train_cv, y_val_cv = y.iloc[train_idx], y.iloc[val_idx]
        
        model = xgb.XGBRegressor(**model_params)
        model.fit(
            X_train_cv, y_train_cv,
            eval_set=[(X_val_cv, y_val_cv)],
            early_stopping_rounds=30,
            verbose=False
        )
        
        y_pred = model.predict(X_val_cv)
        rmse = np.sqrt(mean_squared_error(y_val_cv, y_pred))
        cv_scores.append(rmse)
    
    return {
        'mean_cv_score': np.mean(cv_scores),
        'std_cv_score': np.std(cv_scores),
        'all_scores': cv_scores
    }