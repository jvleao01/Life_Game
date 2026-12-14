import { CalendarCheck, ChartLine, LayoutDashboard, ListTodo, Settings } from 'lucide-react';
import { NavLink, Outlet } from 'react-router-dom';

const NAV = [
  { to: '/', label: 'Painel', icon: LayoutDashboard, end: true },
  { to: '/hoje', label: 'Hoje', icon: CalendarCheck },
  { to: '/tarefas', label: 'Tarefas', icon: ListTodo },
  { to: '/historico', label: 'Histórico', icon: ChartLine },
  { to: '/ajustes', label: 'Ajustes', icon: Settings },
];

export default function Layout() {
  return (
    <div className="shell">
      <nav className="nav" aria-label="Navegação principal">
        <div className="nav__brand">
          <span className="nav__logo" aria-hidden="true">LG</span>
          <span className="nav__title">Life Game</span>
        </div>
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className="nav__link">
            <Icon size={22} aria-hidden="true" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
