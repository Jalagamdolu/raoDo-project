import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import SQLAnalytics from './pages/SQLAnalytics';
import MongoAnalytics from './pages/MongoAnalytics';
import PythonProcessing from './pages/PythonProcessing';
import Insights from './pages/Insights';
import './index.css';

function App() {
  return (
    <Router>
      <div className="app-container">
        <Sidebar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/sql" element={<SQLAnalytics />} />
            <Route path="/mongo" element={<MongoAnalytics />} />
            <Route path="/python" element={<PythonProcessing />} />
            <Route path="/insights" element={<Insights />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
