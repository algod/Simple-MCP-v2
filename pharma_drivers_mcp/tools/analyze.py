"""
SHAP-based drivers analysis for pharmaceutical sales models
"""

import shap
import xgboost as xgb
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, Any, Optional, List, Tuple
import logging
import asyncio
from pathlib import Path
import sys
import base64
from io import BytesIO
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.data_processor import PharmaDataProcessor

logger = logging.getLogger(__name__)

# Configure matplotlib for server environment
plt.switch_backend('Agg')
sns.set_style("whitegrid")


async def generate_shap_analysis(
    model: xgb.XGBRegressor,
    data_path: str,
    top_n_features: int = 20,
    sample_size: Optional[int] = None
) -> Dict[str, Any]:
    """
    Generate comprehensive SHAP analysis for pharmaceutical sales drivers.
    
    Args:
        model: Trained XGBoost model
        data_path: Path to data for SHAP analysis
        top_n_features: Number of top features to analyze
        sample_size: Sample size for SHAP calculation (None for all)
    
    Returns:
        Dictionary with SHAP values, visualizations, and insights
    """
    
    try:
        # Load and prepare data
        processor = PharmaDataProcessor()
        df = processor.load_data(data_path)
        df = processor.create_pharma_features(df)
        df = processor.handle_missing_values(df)
        
        # Get feature columns
        feature_cols = [col for col in df.columns 
                       if col not in ['weekly_sales', 'week_date', 'hcp_id', 'territory_name', 'hcp_name']]
        X = df[feature_cols].select_dtypes(include=['int64', 'float64', 'int32', 'float32'])
        
        # Sample if needed for performance
        if sample_size and len(X) > sample_size:
            X = X.sample(n=sample_size, random_state=42)
            logger.info(f"Using sample of {sample_size} observations for SHAP analysis")
        
        # Create SHAP explainer
        logger.info("Creating SHAP TreeExplainer")
        explainer = shap.TreeExplainer(model)
        
        # Calculate SHAP values
        logger.info("Calculating SHAP values")
        shap_values = explainer.shap_values(X)
        
        # Generate visualizations
        visualizations = {}
        
        # 1. Summary plot
        logger.info("Generating SHAP summary plot")
        visualizations['summary_plot'] = create_summary_plot(
            shap_values, X, top_n_features
        )
        
        # 2. Feature importance bar plot
        visualizations['importance_plot'] = create_importance_plot(
            shap_values, X, top_n_features
        )
        
        # 3. Dependence plots for top features
        logger.info("Generating dependence plots")
        dependence_plots = create_dependence_plots(
            shap_values, X, explainer, top_n=5
        )
        visualizations['dependence_plots'] = dependence_plots
        
        # 4. Waterfall plot for sample predictions
        visualizations['waterfall_sample'] = create_waterfall_plot(
            explainer, X.iloc[0:1]
        )
        
        # Calculate top drivers
        top_drivers = calculate_top_drivers(shap_values, X.columns, top_n_features)
        
        # Generate business insights
        business_insights = generate_business_insights(
            top_drivers, shap_values, X, processor
        )
        
        # Category-level analysis
        category_analysis = analyze_by_category(
            shap_values, X, processor
        )
        
        return {
            'shap_values': shap_values.tolist() if sample_size and sample_size < 1000 else None,
            'top_drivers': top_drivers,
            'visualization_paths': visualizations,
            'business_insights': business_insights,
            'category_analysis': category_analysis,
            'expected_value': float(explainer.expected_value),
            'n_samples_analyzed': len(X)
        }
        
    except Exception as e:
        logger.error(f"Error in SHAP analysis: {e}")
        raise


def create_summary_plot(
    shap_values: np.ndarray,
    X: pd.DataFrame,
    top_n: int = 20
) -> str:
    """Create SHAP summary plot."""
    
    # Get top features by mean absolute SHAP value
    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    top_indices = np.argsort(mean_abs_shap)[-top_n:][::-1]
    
    # Create plot
    fig, ax = plt.subplots(figsize=(12, 8))
    shap.summary_plot(
        shap_values[:, top_indices],
        X.iloc[:, top_indices],
        show=False,
        plot_size=(12, 8)
    )
    
    plt.title('SHAP Summary: Top Drivers of HCP Sales', fontsize=16, pad=20)
    plt.xlabel('SHAP Value (Impact on Weekly Sales)', fontsize=12)
    plt.tight_layout()
    
    # Convert to base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    return f"data:image/png;base64,{image_base64}"


def create_importance_plot(
    shap_values: np.ndarray,
    X: pd.DataFrame,
    top_n: int = 20
) -> str:
    """Create feature importance bar plot."""
    
    # Calculate mean absolute SHAP values
    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    feature_importance = pd.DataFrame({
        'feature': X.columns,
        'importance': mean_abs_shap
    }).sort_values('importance', ascending=False).head(top_n)
    
    # Create plot
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Color code by category
    colors = []
    for feature in feature_importance['feature']:
        if any(x in feature for x in ['email', 'webinar', 'rep_visit', 'digital', 'phone']):
            colors.append('#2E86AB')  # Blue for promotional
        elif any(x in feature for x in ['segment', 'hcp']):
            colors.append('#A23B72')  # Purple for HCP
        elif any(x in feature for x in ['formulary', 'copay', 'prior']):
            colors.append('#F18F01')  # Orange for managed care
        else:
            colors.append('#C73E1D')  # Red for others
    
    ax.barh(range(top_n), feature_importance['importance'], color=colors)
    ax.set_yticks(range(top_n))
    ax.set_yticklabels(feature_importance['feature'])
    ax.set_xlabel('Mean |SHAP value|', fontsize=12)
    ax.set_title('Feature Importance: Key Drivers of HCP Sales', fontsize=14, pad=20)
    
    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#2E86AB', label='Promotional'),
        Patch(facecolor='#A23B72', label='HCP Segment'),
        Patch(facecolor='#F18F01', label='Managed Care'),
        Patch(facecolor='#C73E1D', label='Other')
    ]
    ax.legend(handles=legend_elements, loc='lower right')
    
    plt.tight_layout()
    
    # Convert to base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    return f"data:image/png;base64,{image_base64}"


def create_dependence_plots(
    shap_values: np.ndarray,
    X: pd.DataFrame,
    explainer: shap.TreeExplainer,
    top_n: int = 5
) -> List[str]:
    """Create dependence plots for top features."""
    
    # Get top features
    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    top_indices = np.argsort(mean_abs_shap)[-top_n:][::-1]
    
    plots = []
    for idx in top_indices:
        feature_name = X.columns[idx]
        
        fig, ax = plt.subplots(figsize=(8, 6))
        shap.dependence_plot(
            idx,
            shap_values,
            X,
            interaction_index='auto',
            show=False,
            ax=ax
        )
        
        ax.set_title(f'SHAP Dependence: {feature_name}', fontsize=12)
        ax.set_xlabel(feature_name, fontsize=10)
        ax.set_ylabel('SHAP value', fontsize=10)
        
        plt.tight_layout()
        
        # Convert to base64
        buffer = BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode()
        plt.close()
        
        plots.append(f"data:image/png;base64,{image_base64}")
    
    return plots


def create_waterfall_plot(
    explainer: shap.TreeExplainer,
    X_sample: pd.DataFrame
) -> str:
    """Create waterfall plot for a sample prediction."""
    
    # Calculate SHAP values for sample
    shap_values = explainer.shap_values(X_sample)
    
    # Create explanation object
    explanation = shap.Explanation(
        values=shap_values[0],
        base_values=explainer.expected_value,
        data=X_sample.iloc[0].values,
        feature_names=X_sample.columns.tolist()
    )
    
    # Create waterfall plot
    fig, ax = plt.subplots(figsize=(12, 6))
    shap.waterfall_plot(explanation, max_display=15, show=False)
    plt.title('SHAP Waterfall: Individual HCP Prediction Breakdown', fontsize=12)
    plt.tight_layout()
    
    # Convert to base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    return f"data:image/png;base64,{image_base64}"


def calculate_top_drivers(
    shap_values: np.ndarray,
    feature_names: pd.Index,
    top_n: int = 20
) -> List[Dict[str, Any]]:
    """Calculate top drivers with detailed metrics."""
    
    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    mean_shap = shap_values.mean(axis=0)
    std_shap = shap_values.std(axis=0)
    
    drivers = []
    for i, feature in enumerate(feature_names):
        drivers.append({
            'feature': feature,
            'importance': float(mean_abs_shap[i]),
            'mean_impact': float(mean_shap[i]),
            'std_impact': float(std_shap[i]),
            'positive_pct': float((shap_values[:, i] > 0).mean() * 100),
            'category': categorize_feature(feature)
        })
    
    # Sort by importance
    drivers.sort(key=lambda x: x['importance'], reverse=True)
    
    return drivers[:top_n]


def categorize_feature(feature_name: str) -> str:
    """Categorize feature based on name."""
    
    if any(x in feature_name for x in ['email', 'webinar', 'rep_visit', 'sample', 
                                       'conference', 'digital', 'phone']):
        return 'Promotional'
    elif any(x in feature_name for x in ['month', 'quarter', 'week', 'lag', 'ma']):
        return 'Temporal'
    elif 'segment' in feature_name:
        return 'HCP Segment'
    elif any(x in feature_name for x in ['formulary', 'prior_auth', 'copay', 'market_share']):
        return 'Managed Care'
    elif any(x in feature_name for x in ['patient', 'new_', 'continuing_', 'switched_']):
        return 'Patient Mix'
    elif 'territory' in feature_name:
        return 'Territory'
    elif any(x in feature_name for x in ['competitor', 'share_of_voice']):
        return 'Competitive'
    else:
        return 'Other'


def generate_business_insights(
    top_drivers: List[Dict],
    shap_values: np.ndarray,
    X: pd.DataFrame,
    processor: PharmaDataProcessor
) -> Dict[str, Any]:
    """Generate actionable business insights from SHAP analysis."""
    
    insights = {
        'key_findings': [],
        'recommendations': [],
        'optimization_opportunities': []
    }
    
    # Analyze promotional effectiveness
    promo_drivers = [d for d in top_drivers if d['category'] == 'Promotional']
    if promo_drivers:
        top_promo = promo_drivers[0]
        insights['key_findings'].append(
            f"{top_promo['feature']} is the most impactful promotional activity, "
            f"with {top_promo['positive_pct']:.1f}% positive impact on sales"
        )
        
        # Check digital vs traditional
        digital_impact = sum(d['importance'] for d in promo_drivers 
                           if any(x in d['feature'] for x in ['email', 'webinar', 'digital']))
        traditional_impact = sum(d['importance'] for d in promo_drivers 
                               if any(x in d['feature'] for x in ['rep_visit', 'conference']))
        
        if digital_impact > traditional_impact:
            insights['recommendations'].append(
                "Increase investment in digital channels - showing stronger ROI than traditional channels"
            )
        
    # Analyze HCP segmentation impact
    segment_drivers = [d for d in top_drivers if d['category'] == 'HCP Segment']
    if segment_drivers:
        top_segment = segment_drivers[0]
        insights['key_findings'].append(
            f"HCP segmentation shows significant impact - {top_segment['feature']} "
            f"segment drives {top_segment['importance']:.3f} average SHAP value"
        )
        insights['recommendations'].append(
            "Implement segment-specific promotional strategies for maximum effectiveness"
        )
    
    # Analyze managed care influence
    mc_drivers = [d for d in top_drivers if d['category'] == 'Managed Care']
    if mc_drivers:
        insights['key_findings'].append(
            f"Managed care factors account for {sum(d['importance'] for d in mc_drivers):.2f} "
            "total importance - critical for sales success"
        )
        insights['optimization_opportunities'].append(
            "Partner with market access team to improve formulary positioning"
        )
    
    # Identify underutilized channels
    all_features = list(X.columns)
    low_activity_features = []
    for feature in all_features:
        if 'email' in feature or 'webinar' in feature or 'digital' in feature:
            if X[feature].mean() < X[feature].quantile(0.25):
                low_activity_features.append(feature)
    
    if low_activity_features:
        insights['optimization_opportunities'].append(
            f"Underutilized channels detected: {', '.join(low_activity_features[:3])} - "
            "consider testing increased activity"
        )
    
    # Temporal patterns
    temporal_drivers = [d for d in top_drivers if d['category'] == 'Temporal']
    if temporal_drivers:
        insights['key_findings'].append(
            "Strong temporal patterns detected - timing of promotional activities matters"
        )
        insights['recommendations'].append(
            "Optimize promotional calendar based on seasonal and monthly patterns"
        )
    
    return insights


def analyze_by_category(
    shap_values: np.ndarray,
    X: pd.DataFrame,
    processor: PharmaDataProcessor
) -> Dict[str, Dict[str, float]]:
    """Analyze SHAP values by feature category."""
    
    categories = {
        'Promotional': [],
        'Temporal': [],
        'HCP Segment': [],
        'Managed Care': [],
        'Patient Mix': [],
        'Territory': [],
        'Competitive': [],
        'Other': []
    }
    
    # Categorize all features
    for i, feature in enumerate(X.columns):
        category = categorize_feature(feature)
        categories[category].append(i)
    
    # Calculate category-level metrics
    category_analysis = {}
    
    for category, indices in categories.items():
        if indices:
            category_shap = shap_values[:, indices]
            category_analysis[category] = {
                'total_importance': float(np.abs(category_shap).mean()),
                'mean_impact': float(category_shap.mean()),
                'positive_impact_pct': float((category_shap > 0).mean() * 100),
                'n_features': len(indices),
                'top_feature_idx': indices[np.argmax(np.abs(category_shap).mean(axis=0))],
                'top_feature': X.columns[indices[np.argmax(np.abs(category_shap).mean(axis=0))]]
            }
    
    # Sort by total importance
    category_analysis = dict(sorted(
        category_analysis.items(),
        key=lambda x: x[1]['total_importance'],
        reverse=True
    ))
    
    return category_analysis