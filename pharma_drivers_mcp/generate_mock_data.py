#!/usr/bin/env python
"""
Generate mock pharmaceutical sales data for testing the MCP module
"""

from utils.sample_data_generator import generate_sample_pharma_data
import pandas as pd
from datetime import datetime

print("="*60)
print("Generating Mock Pharmaceutical Sales Data")
print("="*60)

# Generate 12 months of realistic pharmaceutical sales data
df = generate_sample_pharma_data(
    n_weeks=52,  # 12 months of weekly data
    n_hcps=200,  # 200 HCPs for good diversity
    n_territories=15,  # 15 territories
    start_date='2023-01-01',
    output_path='./data/mock_hcp_sales_data.csv',
    seed=42
)

print(f"\n✓ Generated mock data with {len(df):,} records")
print(f"✓ Date range: {df['week_date'].min()} to {df['week_date'].max()}")
print(f"✓ Total HCPs: {df['hcp_id'].nunique()}")
print(f"✓ Total territories: {df['territory'].nunique()}")
print(f"✓ Average weekly sales: ${df['weekly_sales'].mean():,.2f}")
print(f"✓ File saved to: ./data/mock_hcp_sales_data.csv")

# Display data summary
print("\n" + "="*60)
print("Data Summary")
print("="*60)

# HCP Segment distribution
print("\nHCP Segment Distribution:")
segment_dist = df.groupby('hcp_segment')['hcp_id'].nunique()
for segment, count in segment_dist.items():
    print(f"  {segment}: {count} HCPs")

# Promotional activity summary
print("\nPromotional Activity (Weekly Averages):")
promo_cols = ['rep_visits', 'email_count', 'webinar_count', 
              'samples_distributed', 'digital_impressions', 'phone_calls']
for col in promo_cols:
    print(f"  {col}: {df[col].mean():.2f}")

# Managed care distribution
print("\nFormulary Tier Distribution:")
formulary_dist = df['formulary_tier'].value_counts(normalize=True) * 100
for tier, pct in formulary_dist.items():
    print(f"  {tier}: {pct:.1f}%")

# Sales statistics
print("\nSales Statistics:")
print(f"  Total Sales: ${df['weekly_sales'].sum():,.0f}")
print(f"  Min Weekly Sales: ${df['weekly_sales'].min():,.0f}")
print(f"  Max Weekly Sales: ${df['weekly_sales'].max():,.0f}")
print(f"  Median Weekly Sales: ${df['weekly_sales'].median():,.0f}")
print(f"  Std Dev: ${df['weekly_sales'].std():,.0f}")

# Top performing territories
print("\nTop 5 Territories by Average Sales:")
top_territories = df.groupby('territory')['weekly_sales'].mean().sort_values(ascending=False).head()
for territory, avg_sales in top_territories.items():
    print(f"  {territory}: ${avg_sales:,.0f}")

print("\n" + "="*60)
print("Mock data generation complete!")
print("\nYou can now use './data/mock_hcp_sales_data.csv' as input")
print("for the MCP server tools.")
print("="*60)