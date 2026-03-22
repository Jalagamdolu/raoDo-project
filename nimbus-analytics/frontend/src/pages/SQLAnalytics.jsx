import { useState, useEffect } from 'react';

export default function SQLAnalytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://localhost:8000/api/sql/metrics')
      .then(res => res.json())
      .then(d => {
        setData(d);
        setLoading(false);
      });
  }, []);

  if (loading) return <div className="loader-container"><div className="loader"></div></div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>SQL Analytics Module</h1>
          <p>Relational Data (PostgreSQL) - Plans, LTV, and Support Tickets</p>
        </div>
      </div>

      <div className="card-grid">
        <div className="card" style={{gridColumn: 'span 2'}}>
          <h3>Top 10 Customers by Lifetime Value (Window Functions)</h3>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Customer ID</th>
                  <th>Name</th>
                  <th>Total LTV</th>
                </tr>
              </thead>
              <tbody>
                {data.ltv_ranking.map((row, i) => (
                  <tr key={i}>
                    <td><span className="badge active">#{row.ltv_rank}</span></td>
                    <td style={{fontFamily: 'monospace'}}>{row.id}</td>
                    <td>{row.name}</td>
                    <td style={{fontWeight: 'bold', color: 'var(--accent-success)'}}>
                      ${row.ltv.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="card-grid">
        <div className="card" style={{gridColumn: 'span 2'}}>
          <h3>Downgrade Risk: Customers downgraded in last 90 days with support tickets</h3>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Customer ID</th>
                  <th>Name</th>
                  <th>Ticket Count</th>
                </tr>
              </thead>
              <tbody>
                {data.downgraded_high_tickets.length > 0 ? (
                  data.downgraded_high_tickets.map((row, i) => (
                    <tr key={i}>
                      <td style={{fontFamily: 'monospace'}}>{row.id}</td>
                      <td>{row.name}</td>
                      <td><span className="badge downgraded">{row.ticket_count} tickets</span></td>
                    </tr>
                  ))
                ) : (
                  <tr><td colSpan="3" style={{textAlign: 'center', padding: '2rem'}}>No high-risk downgrades found.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
