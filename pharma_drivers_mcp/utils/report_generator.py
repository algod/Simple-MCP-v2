"""
Report generation utilities for pharmaceutical sales drivers analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
import json
import asyncio
import logging

logger = logging.getLogger(__name__)


async def generate_executive_report(
    metrics: Dict[str, Any],
    feature_importance: List[tuple],
    shap_values: Optional[np.ndarray],
    output_path: str = "./pharma_sales_report.html",
    include_technical: bool = True
) -> str:
    """
    Generate comprehensive executive report with model performance and insights.
    
    Args:
        metrics: Model performance metrics
        feature_importance: Feature importance rankings
        shap_values: SHAP analysis results
        output_path: Output file path
        include_technical: Whether to include technical appendix
    
    Returns:
        Path to generated report
    """
    
    try:
        # Generate HTML report
        html_content = create_html_report(
            metrics, feature_importance, shap_values, include_technical
        )
        
        # Save report
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"Report generated successfully at {output_path}")
        return str(output_path)
        
    except Exception as e:
        logger.error(f"Error generating report: {e}")
        raise


def create_html_report(
    metrics: Dict[str, Any],
    feature_importance: List[tuple],
    shap_values: Optional[np.ndarray],
    include_technical: bool
) -> str:
    """Create formatted HTML report."""
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Extract key metrics
    test_metrics = metrics.get('test', {})
    train_metrics = metrics.get('train', {})
    
    # Format feature importance
    top_features_html = format_feature_importance(feature_importance[:10])
    
    # Create executive summary
    executive_summary = create_executive_summary(metrics, feature_importance)
    
    # Create recommendations
    recommendations = create_recommendations(feature_importance, metrics)
    
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Pharmaceutical Sales Drivers Analysis Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        
        .header .subtitle {{
            font-size: 1.2em;
            opacity: 0.9;
        }}
        
        .header .timestamp {{
            font-size: 0.9em;
            opacity: 0.8;
            margin-top: 10px;
        }}
        
        .section {{
            background: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.08);
        }}
        
        .section h2 {{
            color: #667eea;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #f0f0f0;
        }}
        
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        
        .metric-card {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            border-left: 4px solid #667eea;
        }}
        
        .metric-card .value {{
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
            margin: 10px 0;
        }}
        
        .metric-card .label {{
            color: #666;
            font-size: 0.9em;
            text-transform: uppercase;
        }}
        
        .feature-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        
        .feature-table th {{
            background: #667eea;
            color: white;
            padding: 12px;
            text-align: left;
        }}
        
        .feature-table td {{
            padding: 12px;
            border-bottom: 1px solid #f0f0f0;
        }}
        
        .feature-table tr:hover {{
            background: #f8f9fa;
        }}
        
        .insight-box {{
            background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
            border-left: 4px solid #667eea;
            padding: 20px;
            margin: 20px 0;
            border-radius: 5px;
        }}
        
        .insight-box h3 {{
            color: #667eea;
            margin-bottom: 10px;
        }}
        
        .recommendation {{
            background: #e8f5e9;
            border-left: 4px solid #4caf50;
            padding: 15px;
            margin: 10px 0;
            border-radius: 5px;
        }}
        
        .warning {{
            background: #fff3e0;
            border-left: 4px solid #ff9800;
            padding: 15px;
            margin: 10px 0;
            border-radius: 5px;
        }}
        
        .success {{
            background: #e8f5e9;
            border-left: 4px solid #4caf50;
            padding: 15px;
            margin: 10px 0;
            border-radius: 5px;
        }}
        
        .chart-container {{
            margin: 20px 0;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 8px;
        }}
        
        .footer {{
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 0.9em;
        }}
        
        .badge {{
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.85em;
            font-weight: bold;
            margin-left: 10px;
        }}
        
        .badge-promo {{ background: #e3f2fd; color: #1976d2; }}
        .badge-hcp {{ background: #f3e5f5; color: #7b1fa2; }}
        .badge-mc {{ background: #fff3e0; color: #f57c00; }}
        .badge-temporal {{ background: #e8f5e9; color: #388e3c; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Pharmaceutical Sales Drivers Analysis</h1>
            <div class="subtitle">XGBoost Model Performance & SHAP-based Insights</div>
            <div class="timestamp">Generated: {timestamp}</div>
        </div>
        
        <div class="section">
            <h2>Executive Summary</h2>
            {executive_summary}
        </div>
        
        <div class="section">
            <h2>Model Performance Metrics</h2>
            <div class="metrics-grid">
                <div class="metric-card">
                    <div class="label">Test RMSE</div>
                    <div class="value">{test_metrics.get('rmse', 0):.2f}</div>
                </div>
                <div class="metric-card">
                    <div class="label">Test R²</div>
                    <div class="value">{test_metrics.get('r2', 0):.3f}</div>
                </div>
                <div class="metric-card">
                    <div class="label">Test MAPE</div>
                    <div class="value">{test_metrics.get('mape', 0):.1f}%</div>
                </div>
                <div class="metric-card">
                    <div class="label">Within 10% Accuracy</div>
                    <div class="value">{test_metrics.get('pct_within_10pct', 0):.1f}%</div>
                </div>
            </div>
            
            <div class="insight-box">
                <h3>Model Performance Analysis</h3>
                <p>The model achieves <strong>{test_metrics.get('pct_within_10pct', 0):.1f}%</strong> of predictions 
                within 10% of actual sales, indicating {get_performance_assessment(test_metrics)} predictive accuracy 
                for pharmaceutical sales forecasting.</p>
            </div>
        </div>
        
        <div class="section">
            <h2>Top 10 Sales Drivers</h2>
            {top_features_html}
        </div>
        
        <div class="section">
            <h2>Key Insights & Recommendations</h2>
            {recommendations}
        </div>
        
        <div class="section">
            <h2>Optimization Opportunities</h2>
            <div class="recommendation">
                <strong>Channel Mix Optimization:</strong> Based on feature importance analysis, reallocate 
                promotional budget towards high-impact channels showing stronger ROI.
            </div>
            <div class="recommendation">
                <strong>HCP Segmentation Strategy:</strong> Implement targeted approaches for different HCP 
                segments based on their response patterns to promotional activities.
            </div>
            <div class="recommendation">
                <strong>Timing Optimization:</strong> Leverage temporal patterns to schedule promotional 
                activities during high-impact periods.
            </div>
        </div>
    """
    
    if include_technical:
        html += f"""
        <div class="section">
            <h2>Technical Appendix</h2>
            <h3>Model Configuration</h3>
            <div class="chart-container">
                <p><strong>Algorithm:</strong> XGBoost (Gradient Boosting)</p>
                <p><strong>Training Samples:</strong> {metrics.get('data_shape', {}).get('n_samples_train', 'N/A')}</p>
                <p><strong>Test Samples:</strong> {metrics.get('data_shape', {}).get('n_samples_test', 'N/A')}</p>
                <p><strong>Number of Features:</strong> {metrics.get('data_shape', {}).get('n_features', 'N/A')}</p>
                <p><strong>Cross-Validation:</strong> 5-fold time series split</p>
            </div>
            
            <h3>Performance Comparison</h3>
            <table class="feature-table">
                <thead>
                    <tr>
                        <th>Metric</th>
                        <th>Training Set</th>
                        <th>Test Set</th>
                        <th>Difference</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>RMSE</td>
                        <td>{train_metrics.get('rmse', 0):.2f}</td>
                        <td>{test_metrics.get('rmse', 0):.2f}</td>
                        <td>{(test_metrics.get('rmse', 0) - train_metrics.get('rmse', 0)):.2f}</td>
                    </tr>
                    <tr>
                        <td>MAE</td>
                        <td>{train_metrics.get('mae', 0):.2f}</td>
                        <td>{test_metrics.get('mae', 0):.2f}</td>
                        <td>{(test_metrics.get('mae', 0) - train_metrics.get('mae', 0)):.2f}</td>
                    </tr>
                    <tr>
                        <td>R² Score</td>
                        <td>{train_metrics.get('r2', 0):.3f}</td>
                        <td>{test_metrics.get('r2', 0):.3f}</td>
                        <td>{(test_metrics.get('r2', 0) - train_metrics.get('r2', 0)):.3f}</td>
                    </tr>
                </tbody>
            </table>
        </div>
        """
    
    html += """
        <div class="footer">
            <p>This report was generated automatically using XGBoost and SHAP analysis</p>
            <p>For questions or additional analysis, please contact the Analytics team</p>
        </div>
    </div>
</body>
</html>
    """
    
    return html


def format_feature_importance(feature_importance: List[tuple]) -> str:
    """Format feature importance as HTML table."""
    
    html = """
    <table class="feature-table">
        <thead>
            <tr>
                <th>Rank</th>
                <th>Feature</th>
                <th>Category</th>
                <th>Importance Score</th>
            </tr>
        </thead>
        <tbody>
    """
    
    for i, (feature, importance) in enumerate(feature_importance, 1):
        category = categorize_feature_for_report(feature)
        badge_class = get_badge_class(category)
        
        html += f"""
            <tr>
                <td>{i}</td>
                <td>{feature}</td>
                <td><span class="badge {badge_class}">{category}</span></td>
                <td>{importance:.4f}</td>
            </tr>
        """
    
    html += """
        </tbody>
    </table>
    """
    
    return html


def categorize_feature_for_report(feature_name: str) -> str:
    """Categorize feature for report display."""
    
    if any(x in feature_name for x in ['email', 'webinar', 'rep_visit', 'sample', 
                                       'conference', 'digital', 'phone']):
        return 'Promotional'
    elif any(x in feature_name for x in ['month', 'quarter', 'week', 'lag', 'ma']):
        return 'Temporal'
    elif 'segment' in feature_name:
        return 'HCP Segment'
    elif any(x in feature_name for x in ['formulary', 'prior_auth', 'copay', 'market_share']):
        return 'Managed Care'
    else:
        return 'Other'


def get_badge_class(category: str) -> str:
    """Get CSS badge class for category."""
    
    mapping = {
        'Promotional': 'badge-promo',
        'HCP Segment': 'badge-hcp',
        'Managed Care': 'badge-mc',
        'Temporal': 'badge-temporal'
    }
    return mapping.get(category, 'badge')


def get_performance_assessment(metrics: Dict) -> str:
    """Assess model performance level."""
    
    r2 = metrics.get('r2', 0)
    mape = metrics.get('mape', 100)
    
    if r2 > 0.8 and mape < 10:
        return "excellent"
    elif r2 > 0.7 and mape < 15:
        return "good"
    elif r2 > 0.6 and mape < 20:
        return "moderate"
    else:
        return "needs improvement"


def create_executive_summary(
    metrics: Dict[str, Any],
    feature_importance: List[tuple]
) -> str:
    """Create executive summary section."""
    
    test_metrics = metrics.get('test', {})
    top_features = feature_importance[:3] if feature_importance else []
    
    summary = f"""
    <div class="insight-box">
        <p>The XGBoost model successfully identifies key drivers of HCP pharmaceutical sales with 
        <strong>{test_metrics.get('r2', 0)*100:.1f}%</strong> of variance explained.</p>
        
        <p style="margin-top: 15px;"><strong>Top 3 Drivers:</strong></p>
        <ol>
    """
    
    for feature, importance in top_features:
        category = categorize_feature_for_report(feature)
        summary += f"<li><strong>{feature}</strong> ({category}) - Impact score: {importance:.3f}</li>"
    
    summary += """
        </ol>
        
        <p style="margin-top: 15px;">The model demonstrates strong predictive capability with 
        <strong>{:.1f}%</strong> of predictions falling within 10% of actual sales values, 
        enabling confident resource allocation decisions.</p>
    </div>
    """.format(test_metrics.get('pct_within_10pct', 0))
    
    return summary


def create_recommendations(
    feature_importance: List[tuple],
    metrics: Dict[str, Any]
) -> str:
    """Create actionable recommendations based on analysis."""
    
    recommendations_html = ""
    
    # Analyze top features
    if feature_importance:
        top_feature = feature_importance[0][0]
        
        if 'digital' in top_feature or 'email' in top_feature or 'webinar' in top_feature:
            recommendations_html += """
            <div class="success">
                <strong>Digital Channel Excellence:</strong> Digital promotional activities show the highest 
                impact on sales. Consider increasing digital engagement frequency and testing new digital formats.
            </div>
            """
        
        if 'rep_visit' in top_feature:
            recommendations_html += """
            <div class="success">
                <strong>Sales Force Effectiveness:</strong> In-person rep visits remain a critical driver. 
                Focus on optimizing visit frequency and quality rather than quantity.
            </div>
            """
    
    # Add managed care recommendation if relevant
    mc_features = [f for f, _ in feature_importance[:10] 
                  if any(x in f for x in ['formulary', 'copay', 'prior_auth'])]
    if mc_features:
        recommendations_html += """
        <div class="warning">
            <strong>Market Access Impact:</strong> Managed care factors significantly influence sales. 
            Coordinate with market access team to improve formulary positioning and reduce access barriers.
        </div>
        """
    
    # Add segmentation recommendation
    segment_features = [f for f, _ in feature_importance[:10] if 'segment' in f]
    if segment_features:
        recommendations_html += """
        <div class="recommendation">
            <strong>Segment-Specific Strategies:</strong> HCP segmentation shows differential response 
            to promotional activities. Develop tailored approaches for each segment to maximize ROI.
        </div>
        """
    
    return recommendations_html