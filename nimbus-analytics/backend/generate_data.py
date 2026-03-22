import sqlite3
import json
import random
from datetime import datetime, timedelta
import os

DB_FILE = 'nimbus.db'
JSON_FILE = 'nimbus_events.json'

def random_date(start, end):
    return start + timedelta(
        seconds=random.randint(0, int((end - start).total_seconds())),
    )

def generate_data():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Create tables
    c.execute('''CREATE TABLE plans (id INTEGER PRIMARY KEY, name TEXT, monthly_revenue REAL)''')
    c.execute('''CREATE TABLE customers (id TEXT PRIMARY KEY, name TEXT, join_date TEXT)''')
    c.execute('''CREATE TABLE subscriptions (id INTEGER PRIMARY KEY, customer_id TEXT, plan_id INTEGER, status TEXT, start_date TEXT, end_date TEXT)''')
    c.execute('''CREATE TABLE support_tickets (id INTEGER PRIMARY KEY, customer_id TEXT, issue TEXT, created_at TEXT, resolved_at TEXT)''')
    
    # Add Plans
    plans = [(1, 'Basic', 9.99), (2, 'Pro', 29.99), (3, 'Enterprise', 99.99)]
    c.executemany("INSERT INTO plans VALUES (?,?,?)", plans)
    
    customers = []
    subscriptions = []
    support_tickets = []
    
    now = datetime.now()
    two_years_ago = now - timedelta(days=730)
    
    ticket_id = 1
    sub_id = 1
    # 500 customers
    customer_ids = []
    for i in range(1, 501):
        # Anomaly: Mix int and string representation
        cid = str(i) if random.random() < 0.8 else f"{i}   " # some trailing spaces or strings
        
        name = f"Customer {i}"
        join_date = random_date(two_years_ago, now)
        customers.append((cid, name, join_date.strftime('%Y-%m-%d')))
        customer_ids.append(cid)
        
        # Subscription
        plan_id = random.choices([1,2,3], weights=[0.5, 0.3, 0.2])[0]
        status = random.choices(['active', 'downgraded', 'inactive'], weights=[0.7, 0.1, 0.2])[0]
        start_date = join_date
        end_date = None
        if status != 'active':
            end_date = random_date(start_date, now).strftime('%Y-%m-%d')
            
        subscriptions.append((sub_id, cid, plan_id, status, start_date.strftime('%Y-%m-%d'), end_date))
        sub_id += 1
        
        # Support tickets
        num_tickets = random.choices([0, 1, 2, 5], weights=[0.5, 0.3, 0.15, 0.05])[0]
        for _ in range(num_tickets):
            created = random_date(start_date, now)
            resolved = created + timedelta(days=random.randint(1,5))
            support_tickets.append((ticket_id, cid, "Login issue" if random.random() < 0.5 else "Billing question", created.strftime('%Y-%m-%d'), resolved.strftime('%Y-%m-%d')))
            ticket_id += 1
            
    c.executemany("INSERT INTO customers VALUES (?,?,?)", customers)
    c.executemany("INSERT INTO subscriptions VALUES (?,?,?,?,?,?)", subscriptions)
    c.executemany("INSERT INTO support_tickets VALUES (?,?,?,?,?)", support_tickets)
    
    conn.commit()
    conn.close()
    
    # JSON Data (MongoDB Mock)
    activity_logs = []
    onboarding_events = []
    nps_responses = []
    
    for cid in customer_ids:
        # Anomaly: Inconsistent keys
        id_key = random.choice(["customer_id", "customerId", "userId"])
        
        # Activities
        num_activities = random.randint(1, 50)
        # Low engagement for churners
        sub = next(s for s in subscriptions if s[1] == cid)
        if sub[3] != 'active':
            num_activities = random.randint(1, 10)
            
        for _ in range(num_activities):
            log = {id_key: cid}
            log['duration_seconds'] = random.randint(10, 300) if random.random() < 0.9 else None # some nulls
            log['feature_used'] = random.choice(['Dashboard', 'Reports', 'Settings', 'Export'])
            
            # Anomaly: Mixed timestamp formats
            act_time = random_date(two_years_ago, now)
            if random.random() < 0.5:
                log['timestamp'] = act_time.isoformat()
            else:
                log['timestamp'] = act_time.strftime('%m/%d/%Y %I:%M %p')
                
            activity_logs.append(log)
            
            # Anomaly: Duplicates
            if random.random() < 0.05:
                activity_logs.append(log.copy())
                
        # Onboarding
        if random.random() < 0.8:
            onboarding_events.append({"customer_id": cid, "step": "completed", "date": join_date.isoformat()})
            
        # NPS
        if random.random() < 0.3:
            nps = random.randint(1, 10)
            if sub[3] != 'active':
                nps = random.randint(1, 5)
            nps_responses.append({"customerId": cid, "score": nps})
            
    # Orphans
    for i in range(1001, 1050):
        activity_logs.append({"userId": str(i), "timestamp": now.isoformat(), "duration_seconds": 50, "feature_used": "Dashboard"})
        
    random.shuffle(activity_logs)
    
    mongo_data = {
        "user_activity_logs": activity_logs,
        "onboarding_events": onboarding_events,
        "nps_survey_responses": nps_responses
    }
    
    with open(JSON_FILE, 'w') as f:
        json.dump(mongo_data, f, indent=2)
        
    print("Mock databases created successfully.")

if __name__ == '__main__':
    generate_data()
