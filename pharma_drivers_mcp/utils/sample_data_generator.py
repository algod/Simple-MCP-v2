"""
Sample data generator for testing pharmaceutical sales drivers analysis
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def generate_sample_pharma_data(
    n_weeks: int = 52,
    n_hcps: int = 100,
    n_territories: int = 10,
    start_date: str = "2023-01-01",
    output_path: Optional[str] = None,
    seed: int = 42
) -> pd.DataFrame:
    """
    Generate realistic pharmaceutical sales data for testing.
    
    Args:
        n_weeks: Number of weeks of data to generate
        n_hcps: Number of HCPs to simulate
        n_territories: Number of territories
        start_date: Start date for the data
        output_path: Optional path to save the generated data
        seed: Random seed for reproducibility
    
    Returns:
        DataFrame with simulated pharmaceutical sales data
    """
    
    np.random.seed(seed)
    logger.info(f"Generating sample data: {n_weeks} weeks, {n_hcps} HCPs, {n_territories} territories")
    
    # Generate date range
    start = pd.to_datetime(start_date)
    dates = [start + timedelta(weeks=i) for i in range(n_weeks)]
    
    # HCP segments
    segments = ['High Prescriber', 'Medium Prescriber', 'Low Prescriber', 'New Prescriber']
    segment_weights = [0.15, 0.35, 0.35, 0.15]
    
    # Territory names
    territories = [f"Territory_{i+1}" for i in range(n_territories)]
    
    # Urban/Rural distribution
    urban_rural = ['urban', 'suburban', 'rural']
    urban_weights = [0.4, 0.4, 0.2]
    
    # Formulary tiers
    formulary_tiers = ['Tier 1', 'Tier 2', 'Tier 3', 'Not Covered']
    formulary_weights = [0.2, 0.4, 0.3, 0.1]
    
    # Generate data
    data = []
    
    for week_date in dates:
        week_num = (week_date - start).days // 7
        month = week_date.month
        quarter = (month - 1) // 3 + 1
        
        for hcp_id in range(n_hcps):
            # Fixed HCP characteristics
            hcp_segment = np.random.choice(segments, p=segment_weights) if week_num == 0 else None
            territory = territories[hcp_id % n_territories]
            location = np.random.choice(urban_rural, p=urban_weights) if week_num == 0 else None
            
            # Get stored values for consistency
            if week_num > 0:
                prev_data = [d for d in data if d['hcp_id'] == f'HCP_{hcp_id:04d}']
                if prev_data:
                    hcp_segment = prev_data[0]['hcp_segment']
                    location = prev_data[0]['urban_rural']
            
            # Seasonal factor
            seasonal_factor = 1 + 0.2 * np.sin(2 * np.pi * week_num / 52)
            
            # Segment-based baseline
            segment_baselines = {
                'High Prescriber': 5000,
                'Medium Prescriber': 2000,
                'Low Prescriber': 500,
                'New Prescriber': 100
            }
            baseline = segment_baselines.get(hcp_segment, 1000)
            
            # Promotional activities (with realistic correlations)
            rep_visits = np.random.poisson(2 if hcp_segment == 'High Prescriber' else 1)
            email_count = np.random.poisson(5 if week_num % 2 == 0 else 3)
            webinar_count = np.random.binomial(1, 0.3 if month % 3 == 0 else 0.1)
            samples_distributed = rep_visits * np.random.poisson(10) if rep_visits > 0 else 0
            conference_attendees = np.random.binomial(1, 0.1) * np.random.randint(0, 5)
            digital_impressions = email_count * np.random.randint(10, 50)
            phone_calls = np.random.poisson(1 if hcp_segment != 'Low Prescriber' else 0)
            
            # Managed care factors
            formulary_tier = np.random.choice(formulary_tiers, p=formulary_weights)
            prior_auth_required = 1 if formulary_tier in ['Tier 3', 'Not Covered'] else 0
            copay_amount = {'Tier 1': 10, 'Tier 2': 25, 'Tier 3': 50, 'Not Covered': 100}[formulary_tier]
            
            # Market dynamics
            market_share = np.random.uniform(0.1, 0.4)
            competitor_spend = np.random.exponential(5000)
            total_spend = (rep_visits * 500 + email_count * 10 + webinar_count * 200 + 
                          samples_distributed * 5 + digital_impressions * 0.5)
            
            # Patient mix
            total_patients = np.random.poisson(50 if hcp_segment == 'High Prescriber' else 20)
            new_patients = np.random.binomial(total_patients, 0.2)
            continuing_patients = total_patients - new_patients
            switched_patients = np.random.binomial(new_patients, 0.3)
            patient_age_avg = np.random.normal(55, 10)
            patient_severity_score = np.random.uniform(1, 10)
            
            # Calculate sales with realistic drivers
            sales = baseline * seasonal_factor
            
            # Promotional impact
            sales *= (1 + 0.1 * rep_visits)
            sales *= (1 + 0.02 * email_count)
            sales *= (1 + 0.15 * webinar_count)
            sales *= (1 + 0.001 * samples_distributed)
            sales *= (1 + 0.05 * phone_calls)
            
            # Managed care impact
            if formulary_tier == 'Tier 1':
                sales *= 1.3
            elif formulary_tier == 'Tier 2':
                sales *= 1.1
            elif formulary_tier == 'Tier 3':
                sales *= 0.8
            else:
                sales *= 0.5
            
            # Patient mix impact
            sales *= (1 + 0.01 * new_patients)
            sales *= (1 + 0.005 * continuing_patients)
            
            # Location impact
            if location == 'urban':
                sales *= 1.2
            elif location == 'suburban':
                sales *= 1.1
            else:
                sales *= 0.9
            
            # Add noise
            sales *= np.random.uniform(0.8, 1.2)
            
            # Create record
            record = {
                'week_date': week_date,
                'hcp_id': f'HCP_{hcp_id:04d}',
                'hcp_segment': hcp_segment,
                'territory': territory,
                'urban_rural': location,
                'weekly_sales': max(0, int(sales)),
                
                # Promotional activities
                'rep_visits': rep_visits,
                'email_count': email_count,
                'webinar_count': webinar_count,
                'samples_distributed': samples_distributed,
                'conference_attendees': conference_attendees,
                'digital_impressions': digital_impressions,
                'phone_calls': phone_calls,
                
                # Managed care
                'formulary_tier': formulary_tier,
                'prior_auth_required': prior_auth_required,
                'copay_amount': copay_amount,
                'market_share': market_share,
                
                # Competition
                'competitor_spend': competitor_spend,
                'total_spend': total_spend,
                
                # Patient mix
                'total_patients': total_patients,
                'new_patients': new_patients,
                'continuing_patients': continuing_patients,
                'switched_patients': switched_patients,
                'patient_age_avg': patient_age_avg,
                'patient_severity_score': patient_severity_score
            }
            
            data.append(record)
    
    # Create DataFrame
    df = pd.DataFrame(data)
    
    # Sort by date and HCP
    df = df.sort_values(['week_date', 'hcp_id'])
    
    # Add some missing values for realism
    missing_cols = ['conference_attendees', 'patient_age_avg', 'patient_severity_score']
    for col in missing_cols:
        mask = np.random.random(len(df)) < 0.05  # 5% missing
        df.loc[mask, col] = np.nan
    
    logger.info(f"Generated {len(df)} records with {df.shape[1]} columns")
    
    # Save if output path provided
    if output_path:
        if output_path.endswith('.csv'):
            df.to_csv(output_path, index=False)
        elif output_path.endswith('.parquet'):
            df.to_parquet(output_path, index=False)
        logger.info(f"Data saved to {output_path}")
    
    return df


def generate_test_scenarios():
    """Generate multiple test scenarios with different characteristics."""
    
    scenarios = {
        'standard': {
            'n_weeks': 52,
            'n_hcps': 100,
            'n_territories': 10,
            'description': 'Standard 1-year dataset with 100 HCPs'
        },
        'small': {
            'n_weeks': 12,
            'n_hcps': 20,
            'n_territories': 3,
            'description': 'Small dataset for quick testing'
        },
        'large': {
            'n_weeks': 104,
            'n_hcps': 500,
            'n_territories': 20,
            'description': 'Large 2-year dataset for performance testing'
        },
        'seasonal': {
            'n_weeks': 52,
            'n_hcps': 50,
            'n_territories': 5,
            'start_date': '2023-01-01',
            'description': 'Full year to capture seasonal patterns'
        }
    }
    
    generated_files = []
    
    for scenario_name, params in scenarios.items():
        output_file = f"./data/sample_{scenario_name}.csv"
        df = generate_sample_pharma_data(
            output_path=output_file,
            **{k: v for k, v in params.items() if k != 'description'}
        )
        generated_files.append({
            'name': scenario_name,
            'file': output_file,
            'description': params['description'],
            'shape': df.shape
        })
    
    return generated_files


if __name__ == "__main__":
    # Generate default sample data
    df = generate_sample_pharma_data(
        n_weeks=52,
        n_hcps=100,
        n_territories=10,
        output_path="./data/sample_pharma_sales.csv"
    )
    
    print(f"Sample data generated with shape: {df.shape}")
    print(f"\nColumns: {df.columns.tolist()}")
    print(f"\nFirst few rows:")
    print(df.head())
    print(f"\nSummary statistics:")
    print(df.describe())