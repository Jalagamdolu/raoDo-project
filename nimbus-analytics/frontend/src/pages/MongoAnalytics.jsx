import { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export default function MongoAnalytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://localhost:8000/api/mongo/metrics')
      .then(res => res.json())
      .then(d => {
        setData(d);
        setLoading(false);
      });
  }, []);

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;

  const featureData = Object.keys(data.feature_frequency).map(key => ({
    name: key,
    value: data.feature_frequency[key]
  }));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>MongoDB Analytics Module</h1>
          <p>NoSQL Event Data - Usage, Telemetry, and Engagement</p>
        </div>
      </div>

      <div className="card-grid">
        <div className="card">
          <h3>Daily Active Users (DAU)</h3>
          <div className="kpi-value">{Math.round(data.dau)}</div>
          <span className="kpi-trend positive">Avg unique users/day</span>
        </div>
        <div className="card">
          <h3>Avg Session Duration</h3>
          <div className="kpi-value">{Math.round(data.avg_session_duration)}s</div>
          <span className="kpi-trend positive">~{Math.round(data.avg_session_duration/60)} mins</span>
        </div>
        <div className="card">
          <h3>Sessions / User / Week</h3>
          <div className="kpi-value">{data.sessions_per_user_per_week.toFixed(1)}</div>
          <span className="kpi-trend positive">Healthy engagement</span>
        </div>
      </div>

      <div className="card-grid">
        <div className="card" style={{gridColumn: 'span 2'}}>
          <h3>Feature Usage Frequency</h3>
          <p style={{color: 'var(--text-secondary)', marginBottom: '1rem'}}>
            Data cleaned, missing values omitted, missing date headers parsed.
          </p>
          <div style={{height: 300}}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={featureData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
                <XAxis dataKey="name" stroke="#8b949e" />
                <YAxis stroke="#8b949e" />
                <Tooltip cursor={{fill: 'rgba(255,255,255,0.05)'}} contentStyle={{backgroundColor: '#161b22', borderColor: '#30363d', color: '#fff'}} />
                <Bar dataKey="value" fill="#bc8cff" radius={[4, 4, 0, 0]} name="Events" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
