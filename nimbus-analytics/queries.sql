-- NimbusAI PostgreSQL Queries for Customer Churn & Retention Analytics

-- 1. Active customers per plan
SELECT p.name as plan_name, COUNT(s.id) as active_customers
FROM plans p
LEFT JOIN subscriptions s ON p.id = s.plan_id AND s.status = 'active'
GROUP BY p.name;

-- 2. Average Monthly Recurring Revenue (MRR) per plan
SELECT p.name as plan_name, AVG(p.monthly_revenue) as avg_mrr, SUM(p.monthly_revenue) as total_mrr
FROM plans p
JOIN subscriptions s ON p.id = s.plan_id
WHERE s.status = 'active'
GROUP BY p.name;

-- 3. Average tickets per customer
SELECT 
    (CAST((SELECT COUNT(*) FROM support_tickets) AS FLOAT) / 
    (SELECT COUNT(*) FROM customers)) as avg_tickets_per_customer;

-- 4. Customer lifetime value ranking using window functions
WITH ltv_calc AS (
    SELECT c.id, c.name, SUM(p.monthly_revenue) as ltv
    FROM customers c
    JOIN subscriptions s ON c.id = s.customer_id
    JOIN plans p ON s.plan_id = p.id
    GROUP BY c.id, c.name
)
SELECT id, name, ltv, RANK() OVER (ORDER BY COALESCE(ltv, 0) DESC) as ltv_rank
FROM ltv_calc
LIMIT 10;

-- 5. High Churn Risk Segments: Customers downgraded in last 90 days with high support tickets
SELECT c.id, c.name, COUNT(t.id) as ticket_count
FROM customers c
JOIN subscriptions s ON c.id = s.customer_id
JOIN support_tickets t ON c.id = t.customer_id
WHERE s.status = 'downgraded' AND s.end_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY c.id, c.name
HAVING COUNT(t.id) >= 2;

-- 6. Monthly churn trends
SELECT TO_CHAR(end_date, 'YYYY-MM') as churn_month, COUNT(*) as churn_count
FROM subscriptions
WHERE status != 'active' AND end_date IS NOT NULL
GROUP BY TO_CHAR(end_date, 'YYYY-MM')
ORDER BY churn_month DESC
LIMIT 12;
