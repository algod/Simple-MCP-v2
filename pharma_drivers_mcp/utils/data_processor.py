"""
Data processing utilities for pharmaceutical sales and marketing data
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class PharmaDataProcessor:
    """Process pharmaceutical sales data with industry-specific features."""
    
    def __init__(self):
        self.feature_columns = []
        self.target_column = None
        
    def load_data(self, file_path: str) -> pd.DataFrame:
        """Load data from CSV or Parquet file."""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Data file not found: {file_path}")
        
        if path.suffix.lower() == '.csv':
            df = pd.read_csv(file_path)
        elif path.suffix.lower() == '.parquet':
            df = pd.read_parquet(file_path)
        else:
            raise ValueError(f"Unsupported file format: {path.suffix}")
        
        logger.info(f"Loaded data with shape: {df.shape}")
        return df
    
    def create_pharma_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create pharmaceutical industry-specific features."""
        df = df.copy()
        
        # Time-based features
        if 'week_date' in df.columns:
            df['week_date'] = pd.to_datetime(df['week_date'])
            df['month'] = df['week_date'].dt.month
            df['quarter'] = df['week_date'].dt.quarter
            df['week_of_month'] = df['week_date'].dt.day // 7 + 1
            df['is_month_end'] = df['week_date'].dt.is_month_end.astype(int)
            df['is_quarter_end'] = df['week_date'].dt.is_quarter_end.astype(int)
        
        # Promotional activity features
        promo_cols = ['email_count', 'webinar_count', 'rep_visits', 'samples_distributed',
                     'conference_attendees', 'digital_impressions', 'phone_calls']
        
        for col in promo_cols:
            if col in df.columns:
                # Create lag features (1, 2, 4 weeks)
                for lag in [1, 2, 4]:
                    df[f'{col}_lag{lag}'] = df[col].shift(lag)
                
                # Rolling averages (3, 6, 12 weeks)
                for window in [3, 6, 12]:
                    df[f'{col}_ma{window}'] = df[col].rolling(window=window, min_periods=1).mean()
                
                # Cumulative features
                df[f'{col}_cumsum'] = df[col].cumsum()
        
        # HCP engagement metrics
        if 'hcp_segment' in df.columns:
            # One-hot encode HCP segments
            hcp_dummies = pd.get_dummies(df['hcp_segment'], prefix='segment')
            df = pd.concat([df, hcp_dummies], axis=1)
        
        # Interaction features
        if 'rep_visits' in df.columns and 'digital_impressions' in df.columns:
            df['omnichannel_engagement'] = df['rep_visits'] + df['digital_impressions']
            df['digital_to_rep_ratio'] = df['digital_impressions'] / (df['rep_visits'] + 1)
        
        if 'samples_distributed' in df.columns and 'weekly_sales' in df.columns:
            df['samples_to_sales_ratio'] = df['samples_distributed'] / (df['weekly_sales'] + 1)
        
        # Managed care and market access features
        managed_care_cols = ['formulary_tier', 'prior_auth_required', 'copay_amount',
                           'market_share', 'competitor_activity']
        
        for col in managed_care_cols:
            if col in df.columns:
                if df[col].dtype == 'object':
                    # Encode categorical variables
                    df[f'{col}_encoded'] = pd.factorize(df[col])[0]
                else:
                    # Normalize numerical variables
                    df[f'{col}_normalized'] = (df[col] - df[col].mean()) / (df[col].std() + 1e-8)
        
        # Patient mix features
        patient_cols = ['new_patients', 'continuing_patients', 'switched_patients',
                       'patient_age_avg', 'patient_severity_score']
        
        for col in patient_cols:
            if col in df.columns:
                # Create percentage features
                if 'total_patients' in df.columns:
                    df[f'{col}_pct'] = df[col] / (df['total_patients'] + 1)
        
        # Territory and geography features
        if 'territory' in df.columns:
            territory_dummies = pd.get_dummies(df['territory'], prefix='territory')
            df = pd.concat([df, territory_dummies], axis=1)
        
        if 'urban_rural' in df.columns:
            df['is_urban'] = (df['urban_rural'] == 'urban').astype(int)
        
        # Competitive dynamics
        if 'competitor_spend' in df.columns and 'total_spend' in df.columns:
            df['share_of_voice'] = df['total_spend'] / (df['competitor_spend'] + df['total_spend'] + 1)
        
        return df
    
    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values with pharmaceutical-specific logic."""
        df = df.copy()
        
        # Forward fill time series data
        time_series_cols = [col for col in df.columns if any(x in col for x in ['lag', 'ma', 'cumsum'])]
        df[time_series_cols] = df[time_series_cols].ffill()
        
        # Fill promotional activities with 0 (no activity)
        promo_cols = ['email_count', 'webinar_count', 'rep_visits', 'samples_distributed',
                     'conference_attendees', 'digital_impressions', 'phone_calls']
        for col in promo_cols:
            if col in df.columns:
                df[col] = df[col].fillna(0)
        
        # Fill categorical variables with mode
        categorical_cols = df.select_dtypes(include=['object']).columns
        for col in categorical_cols:
            if df[col].notna().any():
                df[col] = df[col].fillna(df[col].mode()[0] if not df[col].mode().empty else 'unknown')
        
        # Fill numerical variables with median
        numerical_cols = df.select_dtypes(include=['int64', 'float64']).columns
        for col in numerical_cols:
            df[col] = df[col].fillna(df[col].median())
        
        return df
    
    def prepare_for_modeling(
        self,
        df: pd.DataFrame,
        target_column: str,
        test_size: float = 0.2,
        time_based_split: bool = True
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """Prepare data for XGBoost modeling."""
        
        # Remove date columns and non-numeric columns for modeling
        feature_cols = [col for col in df.columns if col != target_column and 
                       col not in ['week_date', 'hcp_id', 'territory_name', 'hcp_name']]
        
        # Select only numeric columns
        numeric_df = df[feature_cols].select_dtypes(include=['int64', 'float64', 'int32', 'float32'])
        
        X = numeric_df
        y = df[target_column]
        
        if time_based_split:
            # Time-based split for time series data
            split_idx = int(len(X) * (1 - test_size))
            X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
            y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        else:
            # Random split
            from sklearn.model_selection import train_test_split
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=42
            )
        
        self.feature_columns = list(X.columns)
        self.target_column = target_column
        
        logger.info(f"Train set: {X_train.shape}, Test set: {X_test.shape}")
        logger.info(f"Number of features: {len(self.feature_columns)}")
        
        return X_train, X_test, y_train, y_test
    
    def calculate_business_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        promotion_spend: Optional[np.ndarray] = None
    ) -> Dict[str, float]:
        """Calculate pharmaceutical business-specific metrics."""
        
        from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        
        metrics = {
            'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
            'mae': mean_absolute_error(y_true, y_pred),
            'mape': np.mean(np.abs((y_true - y_pred) / (y_true + 1))) * 100,
            'r2': r2_score(y_true, y_pred)
        }
        
        # Revenue impact metrics
        if promotion_spend is not None:
            roi = (np.sum(y_pred) - np.sum(promotion_spend)) / np.sum(promotion_spend)
            metrics['roi'] = roi
            metrics['revenue_per_dollar_spent'] = np.sum(y_pred) / np.sum(promotion_spend)
        
        # Accuracy buckets for business interpretation
        relative_error = np.abs((y_true - y_pred) / (y_true + 1))
        metrics['pct_within_5pct'] = np.mean(relative_error <= 0.05) * 100
        metrics['pct_within_10pct'] = np.mean(relative_error <= 0.10) * 100
        metrics['pct_within_20pct'] = np.mean(relative_error <= 0.20) * 100
        
        return metrics
    
    def create_feature_metadata(self) -> Dict[str, List[str]]:
        """Create metadata about feature categories for interpretation."""
        
        metadata = {
            'promotional': [],
            'temporal': [],
            'hcp_segment': [],
            'managed_care': [],
            'patient_mix': [],
            'territory': [],
            'competitive': [],
            'interaction': []
        }
        
        for feature in self.feature_columns:
            if any(x in feature for x in ['email', 'webinar', 'rep_visit', 'sample', 'conference', 'digital', 'phone']):
                metadata['promotional'].append(feature)
            elif any(x in feature for x in ['month', 'quarter', 'week', 'lag', 'ma']):
                metadata['temporal'].append(feature)
            elif 'segment' in feature:
                metadata['hcp_segment'].append(feature)
            elif any(x in feature for x in ['formulary', 'prior_auth', 'copay', 'market_share']):
                metadata['managed_care'].append(feature)
            elif any(x in feature for x in ['patient', 'new_', 'continuing_', 'switched_']):
                metadata['patient_mix'].append(feature)
            elif 'territory' in feature:
                metadata['territory'].append(feature)
            elif any(x in feature for x in ['competitor', 'share_of_voice']):
                metadata['competitive'].append(feature)
            elif any(x in feature for x in ['ratio', 'omnichannel']):
                metadata['interaction'].append(feature)
        
        return metadata