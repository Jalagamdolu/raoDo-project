import { useState, useEffect } from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Legend, PieChart, Pie, Cell } from 'recharts';
import { Download } from 'lucide-react';

const COLORS = ['#58a6ff', '#bc8cff', '#f85149', '#2ea043'];

export default function Dashboard() {
  const [sqlData, setSqlData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://localhost:8000/api/sql/metrics')
      .then(res => res.json())
      .then(data => {
        setSqlData(data);
        setLoading(false);
      })
      .catch(err => console.error(err));
  }, []);

  const exportCSV = () => {
    if(!sqlData) return;
    const csvContent = "data:text/csv;charset=utf-8," + 
      "Month,Churn Count\n" +
      sqlData.churn_trends.map(e => `${e.churn_month},${e.churn_count}`).join("\n");
      
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "churn_trends.csv");
    document.body.appendChild(link);
    link.click();
  };

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Executive Dashboard</h1>
          <p>Customer Churn & Retention Overview</p>
        </div>
        <button className="btn" onClick={exportCSV}>
          <Download size={18} /> Export Churn Data
        </button>
      </div>

      <div className="card-grid">
        <div className="card">
          <h3>Total Monthly Revenue (MRR)</h3>
          <div className="kpi-value">
            ${sqlData.avg_mrr.reduce((sum, item) => sum + item.total_mrr, 0).toFixed(2)}
          </div>
          <span className="kpi-trend positive">+12% vs last month</span>
        </div>
        <div className="card">
          <h3>Avg Tickets per Customer</h3>
          <div className="kpi-value">{sqlData.ticket_rate.toFixed(2)}</div>
          <span className="kpi-trend negative">Needs attention</span>
        </div>
        <div className="card">
          <h3>Active Subscribers</h3>
          <div className="kpi-value">
            {sqlData.active_per_plan.reduce((sum, item) => sum + item.active_customers, 0)}
          </div>
          <span className="kpi-trend positive">+5% vs last month</span>
        </div>
      </div>

      <div className="card-grid">
        <div className="card" style={{gridColumn: 'span 2'}}>
          <h3>Monthly Churn Trends</h3>
          <div style={{height: 300}}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={[...sqlData.churn_trends].reverse()}>
                <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                <XAxis dataKey="churn_month" stroke="#8b949e" />
                <YAxis stroke="#8b949e" />
                <Tooltip contentStyle={{backgroundColor: '#161b22', borderColor: '#30363d', color: '#fff'}} />
                <Area type="monotone" dataKey="churn_count" stroke="#f85149" fill="rgba(248,81,73,0.2)" name="Churned Users" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <h3>Subscribers by Plan</h3>
          <div style={{height: 300}}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={sqlData.active_per_plan} dataKey="active_customers" nameKey="plan_name" cx="50%" cy="50%" outerRadius={100} label>
                  {sqlData.active_per_plan.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{backgroundColor: '#161b22', borderColor: '#30363d', color: '#fff'}} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
