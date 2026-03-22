import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Database, Server, Code, Lightbulb } from 'lucide-react';

const Sidebar = () => {
  return (
    <nav className="sidebar">
      <h2>NimbusAI</h2>
      <div className="nav-links">
        <NavLink to="/" className={({isActive}) => isActive ? 'nav-link active' : 'nav-link'}>
          <LayoutDashboard size={20} /> Dashboard
        </NavLink>
        <NavLink to="/sql" className={({isActive}) => isActive ? 'nav-link active' : 'nav-link'}>
          <Database size={20} /> SQL Analytics
        </NavLink>
        <NavLink to="/mongo" className={({isActive}) => isActive ? 'nav-link active' : 'nav-link'}>
          <Server size={20} /> MongoDB
        </NavLink>
        <NavLink to="/python" className={({isActive}) => isActive ? 'nav-link active' : 'nav-link'}>
          <Code size={20} /> Python Merge
        </NavLink>
        <NavLink to="/insights" className={({isActive}) => isActive ? 'nav-link active' : 'nav-link'}>
          <Lightbulb size={20} /> Insights
        </NavLink>
      </div>
    </nav>
  );
};

export default Sidebar;
