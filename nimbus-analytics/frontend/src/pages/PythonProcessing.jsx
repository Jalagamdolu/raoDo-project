import { useState, useEffect } from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from 'recharts';

const COLORS = ['#2ea043', '#f85149'];

export default function PythonProcessing() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://localhost:8000/api/python/processing')
      .then(res => res.json())
      .then(d => {
        setData(d);
        setLoading(false);
      });
  }, []);

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;

  const lowEngData = [
    { name: 'Active', value: data.segments.low_engagement.active },
    { name: 'Churned', value: data.segments.low_engagement.churned }
  ];

  const highEngData = [
    { name: 'Active', value: data.segments.high_engagement.active },
    { name: 'Churned', value: data.segments.high_engagement.churned }
  ];

  const isSignificant = data.hypothesis_test.p_value < 0.05;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Python Data Processing</h1>
          <p>Pandas Merge & Hypothesis Testing</p>
        </div>
      </div>

      <div className="card-grid">
        <div className="card" style={{gridColumn: 'span 2', borderColor: isSignificant ? 'var(--accent-primary)' : 'var(--border-color)'}}>
          <h3>Hypothesis: Low engagement users have higher churn</h3>
          <p style={{margin: '1rem 0'}}>We merged SQL customer data with MongoDB telemetry logs on normalized IDs to compute a composite <b>Engagement Score (0-100)</b> based on sessions, duration, and feature usage.</p>
          
          <div style={{display: 'flex', gap: '2rem', padding: '1rem', background: 'rgba(255,255,255,0.02)', borderRadius: 8}}>
            <div>
              <div style={{fontSize: '0.9rem', color: 'var(--text-secondary)'}}>T-Statistic</div>
              <div style={{fontSize: '1.5rem', fontWeight: 'bold'}}>{data.hypothesis_test.t_statistic.toFixed(2)}</div>
            </div>
            <div>
              <div style={{fontSize: '0.9rem', color: 'var(--text-secondary)'}}>P-Value</div>
              <div style={{fontSize: '1.5rem', fontWeight: 'bold', color: isSignificant ? 'var(--accent-success)' : 'var(--text-primary)'}}>
                {data.hypothesis_test.p_value.toFixed(4)}
              </div>
            </div>
            <div>
              <div style={{fontSize: '0.9rem', color: 'var(--text-secondary)'}}>Conclusion</div>
              <div style={{fontSize: '1.2rem', fontWeight: 'bold', color: isSignificant ? 'var(--accent-primary)' : 'var(--text-primary)', marginTop: 4}}>
                {data.hypothesis_test.conclusion}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="card-grid">
        <div className="card">
          <h3>Low Engagement Segment (&lt; 50 Score)</h3>
          <div style={{height: 250}}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={lowEngData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={60} outerRadius={80} label>
                  {lowEngData.map((e, index) => <Cell key={`cell-${index}`} fill={COLORS[index]} />)}
                </Pie>
                <Tooltip contentStyle={{backgroundColor: '#161b22', borderColor: '#30363d'}} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card">
          <h3>High Engagement Segment (&ge; 50 Score)</h3>
          <div style={{height: 250}}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={highEngData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={60} outerRadius={80} label>
                  {highEngData.map((e, index) => <Cell key={`cell-${index}`} fill={COLORS[index]} />)}
                </Pie>
                <Tooltip contentStyle={{backgroundColor: '#161b22', borderColor: '#30363d'}} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
      
      <div className="card-grid">
        <div className="card" style={{gridColumn: 'span 2'}}>
          <h3>Merged Preview (Pandas Output)</h3>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Customer ID</th>
                  <th>Churned</th>
                  <th>Total Sessions</th>
                  <th>Unique Features</th>
                  <th>Eng. Score</th>
                  <th>Tickets</th>
                </tr>
              </thead>
              <tbody>
                {data.preview.map((row, i) => (
                  <tr key={i}>
                    <td style={{fontFamily: 'monospace'}}>{row.customer_id}</td>
                    <td>{row.churned ? <span className="badge churned">Yes</span> : <span className="badge active">No</span>}</td>
                    <td>{row.total_sessions || 0}</td>
                    <td>{row.unique_features || 0}</td>
                    <td>{row.engagement_score ? row.engagement_score.toFixed(1) : '0.0'}</td>
                    <td>{row.tickets}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
