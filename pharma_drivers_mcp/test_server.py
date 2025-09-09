"""
Test script for Pharmaceutical Sales Drivers Analysis MCP Server
"""

import asyncio
import sys
from pathlib import Path
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from utils.sample_data_generator import generate_sample_pharma_data

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_mcp_server():
    """Test the MCP server functionality."""
    
    logger.info("Starting MCP Server Test Suite")
    logger.info("="*50)
    
    # Step 1: Generate sample data
    logger.info("\n1. Generating sample pharmaceutical sales data...")
    data_path = "./data/test_pharma_sales.csv"
    
    # Ensure data directory exists
    Path("./data").mkdir(exist_ok=True)
    
    df = generate_sample_pharma_data(
        n_weeks=26,  # 6 months of data for faster testing
        n_hcps=50,
        n_territories=5,
        output_path=data_path
    )
    logger.info(f"   ✓ Generated {df.shape[0]} records with {df.shape[1]} columns")
    logger.info(f"   ✓ Data saved to {data_path}")
    
    # Step 2: Import server tools (simulate MCP tool calls)
    logger.info("\n2. Testing MCP tools...")
    
    try:
        from tools.train_model import train_pharma_xgboost
        from tools.optimize import optimize_xgboost_params
        from tools.analyze import generate_shap_analysis
        from utils.report_generator import generate_executive_report
        
        logger.info("   ✓ All modules imported successfully")
        
        # Step 3: Test model training
        logger.info("\n3. Testing XGBoost model training...")
        train_results = await train_pharma_xgboost(
            data_path=data_path,
            target_column="weekly_sales",
            test_size=0.2
        )
        
        test_metrics = train_results['metrics']['test']
        logger.info(f"   ✓ Model trained successfully")
        logger.info(f"   - Test RMSE: {test_metrics['rmse']:.2f}")
        logger.info(f"   - Test R²: {test_metrics['r2']:.3f}")
        logger.info(f"   - Test MAPE: {test_metrics['mape']:.1f}%")
        
        # Step 4: Test hyperparameter optimization (quick test with few trials)
        logger.info("\n4. Testing Optuna hyperparameter optimization...")
        logger.info("   (Running with 5 trials for quick testing)")
        
        optim_results = await optimize_xgboost_params(
            data_path=data_path,
            target_column="weekly_sales",
            n_trials=5,  # Few trials for testing
            cv_folds=3
        )
        
        logger.info(f"   ✓ Optimization completed")
        logger.info(f"   - Best CV Score: {optim_results['best_score']:.4f}")
        logger.info(f"   - Best Test RMSE: {optim_results['best_metrics']['rmse']:.2f}")
        
        # Step 5: Test SHAP analysis
        logger.info("\n5. Testing SHAP drivers analysis...")
        
        shap_results = await generate_shap_analysis(
            model=train_results['model'],
            data_path=data_path,
            top_n_features=10,
            sample_size=100  # Small sample for testing
        )
        
        logger.info(f"   ✓ SHAP analysis completed")
        logger.info(f"   - Analyzed {shap_results['n_samples_analyzed']} samples")
        logger.info(f"   - Top 3 drivers:")
        for i, driver in enumerate(shap_results['top_drivers'][:3], 1):
            logger.info(f"     {i}. {driver['feature']} ({driver['category']}): {driver['importance']:.4f}")
        
        # Step 6: Test report generation
        logger.info("\n6. Testing executive report generation...")
        
        report_path = await generate_executive_report(
            metrics=train_results['metrics'],
            feature_importance=train_results['feature_importance'],
            shap_values=None,  # Skip for testing
            output_path="./reports/test_report.html"
        )
        
        logger.info(f"   ✓ Report generated at {report_path}")
        
        # Summary
        logger.info("\n" + "="*50)
        logger.info("✓ All tests completed successfully!")
        logger.info("\nMCP Server is ready for use with:")
        logger.info("- Claude Desktop")
        logger.info("- Cursor")
        logger.info("- Any MCP-compatible client")
        
        logger.info("\nTo use with Claude Desktop, add to config:")
        logger.info(f'  "command": "python"')
        logger.info(f'  "args": ["{Path(__file__).parent.absolute()}/server.py"]')
        
    except ImportError as e:
        logger.error(f"   ✗ Import error: {e}")
        logger.error("   Please install required packages:")
        logger.error("   pip install -r requirements.txt")
        return False
    
    except Exception as e:
        logger.error(f"   ✗ Test failed: {e}")
        return False
    
    return True


if __name__ == "__main__":
    # Run the test
    success = asyncio.run(test_mcp_server())
    
    if not success:
        sys.exit(1)