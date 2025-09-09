"""
Optuna-based hyperparameter optimization for XGBoost pharmaceutical sales models
"""

import optuna
import xgboost as xgb
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Tuple
import logging
import asyncio
from pathlib import Path
import sys
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_squared_error

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.data_processor import PharmaDataProcessor

logger = logging.getLogger(__name__)

# Suppress Optuna logs during optimization
optuna.logging.set_verbosity(optuna.logging.WARNING)


async def optimize_xgboost_params(
    data_path: str,
    target_column: str = "weekly_sales",
    n_trials: int = 50,
    cv_folds: int = 5,
    timeout: Optional[int] = None,
    test_size: float = 0.2
) -> Dict[str, Any]:
    """
    Optimize XGBoost hyperparameters using Optuna with Bayesian optimization.
    
    Args:
        data_path: Path to the data file
        target_column: Name of target variable
        n_trials: Number of optimization trials
        cv_folds: Number of cross-validation folds
        timeout: Maximum time in seconds for optimization
        test_size: Test set proportion for final evaluation
    
    Returns:
        Dictionary with best parameters, model, and optimization history
    """
    
    try:
        # Load and prepare data
        processor = PharmaDataProcessor()
        df = processor.load_data(data_path)
        df = processor.create_pharma_features(df)
        df = processor.handle_missing_values(df)
        
        # Prepare for modeling
        X_train, X_test, y_train, y_test = processor.prepare_for_modeling(
            df, target_column, test_size, time_based_split=True
        )
        
        # Create objective function for Optuna
        def objective(trial):
            """Objective function for hyperparameter optimization."""
            
            # Suggest hyperparameters with pharmaceutical sales-specific ranges
            params = {
                'objective': 'reg:squarederror',
                'n_estimators': trial.suggest_int('n_estimators', 100, 1000, step=50),
                'max_depth': trial.suggest_int('max_depth', 3, 10),
                'learning_rate': trial.suggest_float('learning_rate', 0.001, 0.3, log=True),
                'min_child_weight': trial.suggest_int('min_child_weight', 1, 20),
                'subsample': trial.suggest_float('subsample', 0.5, 1.0, step=0.05),
                'colsample_bytree': trial.suggest_float('colsample_bytree', 0.5, 1.0, step=0.05),
                'gamma': trial.suggest_float('gamma', 0, 0.5, step=0.05),
                'reg_alpha': trial.suggest_float('reg_alpha', 1e-4, 2.0, log=True),
                'reg_lambda': trial.suggest_float('reg_lambda', 0.1, 10.0, log=True),
                'random_state': 42,
                'n_jobs': -1,
                'verbosity': 0
            }
            
            # Time series cross-validation
            tscv = TimeSeriesSplit(n_splits=cv_folds)
            cv_scores = []
            
            for fold, (train_idx, val_idx) in enumerate(tscv.split(X_train)):
                X_train_cv = X_train.iloc[train_idx]
                X_val_cv = X_train.iloc[val_idx]
                y_train_cv = y_train.iloc[train_idx]
                y_val_cv = y_train.iloc[val_idx]
                
                # Train model
                model = xgb.XGBRegressor(**params)
                
                # Early stopping callback for pruning
                model.fit(
                    X_train_cv, y_train_cv,
                    eval_set=[(X_val_cv, y_val_cv)],
                    early_stopping_rounds=30,
                    verbose=False,
                    callbacks=[optuna.integration.XGBoostPruningCallback(trial, 'validation_0-rmse')]
                )
                
                # Predict and calculate RMSE
                y_pred = model.predict(X_val_cv)
                rmse = np.sqrt(mean_squared_error(y_val_cv, y_pred))
                cv_scores.append(rmse)
                
                # Report intermediate value for pruning
                trial.report(rmse, fold)
                
                # Check if trial should be pruned
                if trial.should_prune():
                    raise optuna.TrialPruned()
            
            return np.mean(cv_scores)
        
        # Create study with pharmaceutical-specific configurations
        study = optuna.create_study(
            direction='minimize',
            sampler=optuna.samplers.TPESampler(seed=42),
            pruner=optuna.pruners.MedianPruner(
                n_startup_trials=10,
                n_warmup_steps=5,
                interval_steps=1
            )
        )
        
        # Optimize with callbacks
        logger.info(f"Starting optimization with {n_trials} trials")
        study.optimize(
            objective,
            n_trials=n_trials,
            timeout=timeout,
            n_jobs=1,  # Set to 1 for XGBoost compatibility
            callbacks=[lambda study, trial: logger.info(f"Trial {trial.number}: {trial.value:.4f}")]
        )
        
        # Get best parameters
        best_params = study.best_params
        best_params.update({
            'objective': 'reg:squarederror',
            'random_state': 42,
            'n_jobs': -1,
            'verbosity': 0
        })
        
        logger.info(f"Best parameters found: {best_params}")
        logger.info(f"Best CV score: {study.best_value:.4f}")
        
        # Train final model with best parameters
        best_model = xgb.XGBRegressor(**best_params)
        best_model.fit(
            X_train, y_train,
            eval_set=[(X_test, y_test)],
            early_stopping_rounds=50,
            verbose=False
        )
        
        # Evaluate on test set
        y_pred_test = best_model.predict(X_test)
        test_metrics = processor.calculate_business_metrics(
            y_test.values, y_pred_test
        )
        
        # Create optimization history summary
        history_summary = create_optimization_summary(study)
        
        # Analyze parameter importance
        param_importance = analyze_parameter_importance(study)
        
        # Get convergence analysis
        convergence_analysis = analyze_convergence(study)
        
        return {
            'best_params': best_params,
            'best_score': study.best_value,
            'best_model': best_model,
            'best_metrics': test_metrics,
            'history_summary': history_summary,
            'param_importance': param_importance,
            'convergence_analysis': convergence_analysis,
            'n_trials': len(study.trials),
            'n_pruned': len(study.get_trials(states=[optuna.trial.TrialState.PRUNED]))
        }
        
    except Exception as e:
        logger.error(f"Error in optimization: {e}")
        raise


def create_optimization_summary(study: optuna.Study) -> Dict[str, Any]:
    """
    Create summary of optimization history.
    
    Args:
        study: Completed Optuna study
    
    Returns:
        Dictionary with optimization summary
    """
    
    trials = study.trials
    completed_trials = [t for t in trials if t.state == optuna.trial.TrialState.COMPLETE]
    
    if not completed_trials:
        return {}
    
    values = [t.value for t in completed_trials]
    
    summary = {
        'best_value': study.best_value,
        'best_trial_number': study.best_trial.number,
        'mean_value': np.mean(values),
        'std_value': np.std(values),
        'min_value': np.min(values),
        'max_value': np.max(values),
        'improvement_from_first': (values[0] - study.best_value) / values[0] * 100,
        'improvement_from_median': (np.median(values) - study.best_value) / np.median(values) * 100
    }
    
    # Find top 5 trials
    top_trials = sorted(completed_trials, key=lambda t: t.value)[:5]
    summary['top_5_trials'] = [
        {
            'trial_number': t.number,
            'value': t.value,
            'params': t.params
        }
        for t in top_trials
    ]
    
    return summary


def analyze_parameter_importance(study: optuna.Study) -> Dict[str, float]:
    """
    Analyze importance of each hyperparameter.
    
    Args:
        study: Completed Optuna study
    
    Returns:
        Dictionary with parameter importance scores
    """
    
    try:
        importance = optuna.importance.get_param_importances(study)
        
        # Sort by importance
        sorted_importance = dict(sorted(
            importance.items(),
            key=lambda x: x[1],
            reverse=True
        ))
        
        # Add interpretation
        interpretations = {
            'n_estimators': 'Number of trees - higher values prevent underfitting',
            'max_depth': 'Tree depth - controls model complexity',
            'learning_rate': 'Step size - balances training speed vs accuracy',
            'min_child_weight': 'Minimum samples in leaf - prevents overfitting',
            'subsample': 'Row sampling - adds randomness to prevent overfitting',
            'colsample_bytree': 'Column sampling - feature selection per tree',
            'gamma': 'Minimum loss reduction - regularization parameter',
            'reg_alpha': 'L1 regularization - feature selection',
            'reg_lambda': 'L2 regularization - prevents large weights'
        }
        
        result = {}
        for param, score in sorted_importance.items():
            result[param] = {
                'importance': score,
                'interpretation': interpretations.get(param, '')
            }
        
        return result
        
    except Exception as e:
        logger.warning(f"Could not calculate parameter importance: {e}")
        return {}


def analyze_convergence(study: optuna.Study) -> Dict[str, Any]:
    """
    Analyze convergence of the optimization process.
    
    Args:
        study: Completed Optuna study
    
    Returns:
        Dictionary with convergence metrics
    """
    
    trials = study.trials
    completed_trials = [t for t in trials if t.state == optuna.trial.TrialState.COMPLETE]
    
    if len(completed_trials) < 10:
        return {'converged': False, 'reason': 'Too few trials'}
    
    values = [t.value for t in completed_trials]
    
    # Calculate rolling best
    rolling_best = []
    current_best = float('inf')
    for v in values:
        current_best = min(current_best, v)
        rolling_best.append(current_best)
    
    # Check for convergence (no improvement in last 20% of trials)
    n_check = max(10, len(values) // 5)
    recent_improvement = rolling_best[-n_check] - rolling_best[-1]
    
    converged = recent_improvement < 0.001 * abs(rolling_best[-1])
    
    # Calculate convergence metrics
    convergence_info = {
        'converged': converged,
        'final_best': rolling_best[-1],
        'improvement_last_20pct': recent_improvement,
        'trials_since_best': len(values) - values.index(min(values)) - 1,
        'convergence_rate': (rolling_best[0] - rolling_best[-1]) / len(rolling_best)
    }
    
    # Find plateau point (where improvement slows)
    improvements = [rolling_best[i-1] - rolling_best[i] for i in range(1, len(rolling_best))]
    avg_improvement = np.mean(improvements[:10]) if len(improvements) > 10 else np.mean(improvements)
    
    plateau_point = None
    for i, imp in enumerate(improvements):
        if imp < 0.1 * avg_improvement:
            plateau_point = i + 1
            break
    
    convergence_info['plateau_at_trial'] = plateau_point
    
    return convergence_info