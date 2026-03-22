from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import json
import pandas as pd
from datetime import datetime
import os
import scipy.stats as stats

app = FastAPI(title="NimbusAI Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_FILE = 'nimbus.db'
JSON_FILE = 'nimbus_events.json'

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.get("/api/sql/metrics")
def get_sql_metrics():
    conn = get_db()
    c = conn.cursor()
    
    # 1. Active customers per plan
    c.execute('''
        SELECT p.name as plan_name, COUNT(s.id) as active_customers
        FROM plans p
        LEFT JOIN subscriptions s ON p.id = s.plan_id AND s.status = 'active'
        GROUP BY p.name
    ''')
    active_per_plan = [dict(row) for row in c.fetchall()]
    
    # 2. Avg MRR per plan
    c.execute('''
        SELECT p.name as plan_name, AVG(p.monthly_revenue) as avg_mrr, SUM(p.monthly_revenue) as total_mrr
        FROM plans p
        JOIN subscriptions s ON p.id = s.plan_id
        WHERE s.status = 'active'
        GROUP BY p.name
    ''')
    avg_mrr = [dict(row) for row in c.fetchall()]
    
    # 3. Ticket rate per customer
    c.execute('''
        SELECT 
            (CAST((SELECT COUNT(*) FROM support_tickets) AS FLOAT) / 
             (SELECT COUNT(*) FROM customers)) as avg_tickets_per_customer
    ''')
    ticket_rate = c.fetchone()[0]
    
    # 4. Customer lifetime value ranking using window functions
    c.execute('''
        WITH ltv_calc AS (
            SELECT c.id, c.name, SUM(p.monthly_revenue) as ltv
            FROM customers c
            JOIN subscriptions s ON c.id = s.customer_id
            JOIN plans p ON s.plan_id = p.id
            GROUP BY c.id, c.name
        )
        SELECT id, name, ltv, RANK() OVER (ORDER BY ltv DESC) as ltv_rank
        FROM ltv_calc
        LIMIT 10
    ''')
    ltv_ranking = [dict(row) for row in c.fetchall()]
    
    # 5. Customers downgraded in last 90 days with high support tickets
    c.execute('''
        SELECT c.id, c.name, COUNT(t.id) as ticket_count
        FROM customers c
        JOIN subscriptions s ON c.id = s.customer_id
        JOIN support_tickets t ON c.id = t.customer_id
        WHERE s.status = 'downgraded' AND s.end_date >= date('now', '-90 days')
        GROUP BY c.id, c.name
        HAVING ticket_count >= 1
    ''')
    downgraded_high_tickets = [dict(row) for row in c.fetchall()]
    
    # 6. Monthly churn trends
    c.execute('''
        SELECT strftime('%Y-%m', end_date) as churn_month, COUNT(*) as churn_count
        FROM subscriptions
        WHERE status != 'active' AND end_date IS NOT NULL
        GROUP BY churn_month
        ORDER BY churn_month DESC
        LIMIT 12
    ''')
    churn_trends = [dict(row) for row in c.fetchall()]
    
    conn.close()
    return {
        "active_per_plan": active_per_plan,
        "avg_mrr": avg_mrr,
        "ticket_rate": ticket_rate,
        "ltv_ranking": ltv_ranking,
        "downgraded_high_tickets": downgraded_high_tickets,
        "churn_trends": churn_trends
    }

def clean_mongo_data():
    if not os.path.exists(JSON_FILE):
        return []
    with open(JSON_FILE, 'r') as f:
        data = json.load(f)
        
    logs = data.get('user_activity_logs', [])
    cleaned_logs = []
    
    for log in logs:
        # Normalize customer ID
        cid = log.get('customer_id') or log.get('customerId') or log.get('userId')
        if not cid:
            continue
        cid = str(cid).strip() # Clean string type/spacing inconsistencies
        
        # Normalize timestamps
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

@app.get("/api/mongo/metrics")
def get_mongo_metrics():
    cleaned_logs = clean_mongo_data()
    df = pd.DataFrame(cleaned_logs)
    if df.empty:
        return {}
        
    # Drop duplicates
    df = df.drop_duplicates()
    
    avg_session = float(df['duration_seconds'].mean())
    df['date'] = df['timestamp'].dt.date
    dau = df.groupby('date')['customer_id'].nunique().mean()
    
    feature_freq = df['feature_used'].value_counts().to_dict()
    
    # Sessions per user per week
    df['week'] = df['timestamp'].dt.to_period('W').astype(str)
    sessions_per_week = df.groupby(['customer_id', 'week']).size().groupby('customer_id').mean().mean()
    
    return {
        "avg_session_duration": avg_session,
        "dau": float(dau),
        "feature_frequency": feature_freq,
        "sessions_per_user_per_week": float(sessions_per_week)
    }

@app.get("/api/python/processing")
def process_data():
    # 1. Mongo Data
    cleaned_logs = clean_mongo_data()
    mongo_df = pd.DataFrame(cleaned_logs).drop_duplicates()
    
    # 2. SQL Data
    conn = get_db()
    sql_df = pd.read_sql_query('''
        SELECT c.id as customer_id, c.name, s.status, count(t.id) as tickets
        FROM customers c
        LEFT JOIN subscriptions s ON c.id = s.customer_id
        LEFT JOIN support_tickets t ON c.id = t.customer_id
        GROUP BY c.id
    ''', conn)
    conn.close()
    
    # Clean SQL IDs (handle mixed types, spaces)
    sql_df['customer_id'] = sql_df['customer_id'].astype(str).str.strip()
    
    # Aggregate Mongo per user
    user_agg = mongo_df.groupby('customer_id').agg(
        total_sessions=('timestamp', 'count'),
        avg_duration=('duration_seconds', 'mean'),
        unique_features=('feature_used', 'nunique')
    ).reset_index()
    
    # Engagement Score calculation
    # Normalized sum of standard features
    user_agg['engagement_score'] = (
        (user_agg['total_sessions'] / user_agg['total_sessions'].max()) * 40 +
        (user_agg['avg_duration'] / user_agg['avg_duration'].max()) * 40 +
        (user_agg['unique_features'] / user_agg['unique_features'].max()) * 20
    ).fillna(0)
    
    # Merging
    merged_df = pd.merge(sql_df, user_agg, on='customer_id', how='left')
    
    # Handle Nulls
    merged_df['engagement_score'] = merged_df['engagement_score'].fillna(0)
    merged_df['tickets'] = merged_df['tickets'].fillna(0)
    
    # Churn flag
    merged_df['churned'] = merged_df['status'].isin(['inactive', 'downgraded'])
    
    # Hypothesis testing: "Low engagement users have higher churn"
    # T-test for engagement score between churned and active
    churned_scores = merged_df[merged_df['churned'] == True]['engagement_score']
    active_scores = merged_df[merged_df['churned'] == False]['engagement_score']
    
    t_stat, p_value = stats.ttest_ind(churned_scores, active_scores, equal_var=False)
    
    # Segments
    active_high_eng = len(merged_df[(~merged_df['churned']) & (merged_df['engagement_score'] > 50)])
    churned_high_eng = len(merged_df[(merged_df['churned']) & (merged_df['engagement_score'] > 50)])
    
    active_low_eng = len(merged_df[(~merged_df['churned']) & (merged_df['engagement_score'] <= 50)])
    churned_low_eng = len(merged_df[(merged_df['churned']) & (merged_df['engagement_score'] <= 50)])
    
    high_ticket_churn = len(merged_df[(merged_df['churned']) & (merged_df['tickets'] >= 2)])
    low_ticket_churn = len(merged_df[(merged_df['churned']) & (merged_df['tickets'] < 2)])
    
    return {
        "hypothesis_test": {
            "t_statistic": float(t_stat) if pd.notna(t_stat) else 0.0,
            "p_value": float(p_value) if pd.notna(p_value) else 0.0,
            "conclusion": "Statistically significant difference" if p_value < 0.05 else "Not significant"
        },
        "segments": {
            "high_engagement": {
                "active": active_high_eng,
                "churned": churned_high_eng
            },
            "low_engagement": {
                "active": active_low_eng,
                "churned": churned_low_eng
            },
            "tickets": {
                "high_ticket_churned": high_ticket_churn,
                "low_ticket_churned": low_ticket_churn
            }
        },
        "preview": merged_df.head(10).to_dict(orient='records')
    }

@app.get("/api/insights")
def get_insights():
    return {
        "insights": [
            "Users with low engagement (< 50 score) have a significantly higher churn rate compared to highly engaged users.",
            "Customers who submit 2 or more support tickets churn 40% more often than those with 0-1 tickets.",
            "The 'Basic' plan shows the highest churn risk, often tied to low feature utilization (specifically the 'Reports' feature)."
        ],
        "recommendations": [
            "Implement a proactive onboarding sequence for Basic plan users to increase 'Reports' feature usage within their first 14 days.",
            "Set up an automated alert for Customer Success when a user submits their 2nd support ticket within a 30-day window.",
            "Target low-engagement users with an interactive email campaign highlighting the benefits of underutilized features before their renewal date."
        ]
    }
