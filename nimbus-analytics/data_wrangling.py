# NimbusAI Data Wrangling and Analysis Script
import pandas as pd
import json
from datetime import datetime
import sqlite3
import scipy.stats as stats
import os

DB_FILE = 'backend/nimbus.db'
JSON_FILE = 'backend/nimbus_events.json'

def clean_mongo_data():
    """Parses mixed timestamps and normalizes inconsistent Keys"""
    with open(JSON_FILE, 'r') as f:
        data = json.load(f)
        
    logs = data.get('user_activity_logs', [])
    cleaned_logs = []
    
    for log in logs:
        # Normalize inconsistent customer ID keys
        cid = log.get('customer_id') or log.get('customerId') or log.get('userId')
        if not cid: continue
        
        # Clean string/int ID types
        cid = str(cid).strip()
        
        # Handle Mixed timestamps (ISO vs standard string)
        raw_ts = log.get('timestamp')
        parsed_ts = None
        if raw_ts:
            try:
                parsed_ts = datetime.fromisoformat(raw_ts.replace('Z', '+00:00'))
            except ValueError:
                try:
                    parsed_ts = datetime.strptime(raw_ts, '%m/%d/%Y %I:%M %p')
                except ValueError:
                    continue
                    
        cleaned_logs.append({
            'customer_id': cid,
            'duration_seconds': log.get('duration_seconds', 0) or 0,
            'feature_used': log.get('feature_used', 'Unknown'),
            'timestamp': parsed_ts
        })
    return cleaned_logs

def wrangle_and_analyze():
    print("1. Extracting and Cleaning MongoDB Logs...")
    mongo_cleaned = clean_mongo_data()
    mongo_df = pd.DataFrame(mongo_cleaned)
    
    # Handle duplicates in MongoDB logs
    print(f"Original Event Count: {len(mongo_df)}")
    mongo_df = mongo_df.drop_duplicates()
    print(f"Deduplicated Event Count: {len(mongo_df)}")
    
    # Aggregate telemetry per user
    user_agg = mongo_df.groupby('customer_id').agg(
        total_sessions=('timestamp', 'count'),
        avg_duration=('duration_seconds', 'mean'),
        unique_features=('feature_used', 'nunique')
    ).reset_index()
    
    # Build Composite Engagement Score
    user_agg['engagement_score'] = (
        (user_agg['total_sessions'] / user_agg['total_sessions'].max()) * 40 +
        (user_agg['avg_duration'] / user_agg['avg_duration'].max()) * 40 +
        (user_agg['unique_features'] / user_agg['unique_features'].max()) * 20
    ).fillna(0)
    
    print("\n2. Extracting PostgreSQL Data...")
    conn = sqlite3.connect(DB_FILE)
    sql_df = pd.read_sql_query('''
        SELECT c.id as customer_id, c.name, s.status, count(t.id) as tickets
        FROM customers c
        LEFT JOIN subscriptions s ON c.id = s.customer_id
        LEFT JOIN support_tickets t ON c.id = t.customer_id
        GROUP BY c.id
    ''', conn)
    conn.close()
    
    # Standardize SQL IDs to match Mongo string format
    sql_df['customer_id'] = sql_df['customer_id'].astype(str).str.strip()
    
    print("\n3. Merging Data Sources...")
    # Left join to preserve all paying customers, regardless of telemetry presence
    merged_df = pd.merge(sql_df, user_agg, on='customer_id', how='left')
    
    # Handle Missing Values resulting from join (Orphan logic)
    merged_df['engagement_score'] = merged_df['engagement_score'].fillna(0)
    merged_df['tickets'] = merged_df['tickets'].fillna(0)
    
    print("\n4. Feature Engineering & Hypothesis Testing...")
    # Create Churn Flag target variable
    merged_df['churned'] = merged_df['status'].isin(['inactive', 'downgraded'])
    
    # Hypothesis: "Low engagement users have higher churn"
    churned_scores = merged_df[merged_df['churned'] == True]['engagement_score']
    active_scores = merged_df[merged_df['churned'] == False]['engagement_score']
    
    # Perform Welch's T-Test
    t_stat, p_value = stats.ttest_ind(churned_scores, active_scores, equal_var=False)
    
    print(f"Hypothesis Test Results:")
    print(f"T-Statistic: {t_stat:.2f}")
    print(f"P-Value: {p_value:.5f}")
    if p_value < 0.05:
        print("Conclusion: Statistically significant difference validated.")
    else:
        print("Conclusion: No significant difference.")
        
    # Final Export for BI Tools
    out_file = "final_analytics_dataset.csv"
    merged_df.to_csv(out_file, index=False)
    print(f"\nFinal cleaned dataset exported to {out_file} for Tableau / PowerBI consumption.")

if __name__ == "__main__":
    wrangle_and_analyze()
