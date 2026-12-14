import {
  CalendarCheck, ChartLine, Gamepad2, LayoutDashboard, ListTodo, Settings, Shapes,
} from 'lucide-react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { useTheme } from '../context/ThemeContext';
import PillNav from './PillNav/PillNav';

const ITEMS = [
  { label: 'Painel', href: '/', icon: <LayoutDashboard aria-hidden="true" /> },
  { label: 'Hoje', href: '/hoje', icon: <CalendarCheck aria-hidden="true" /> },
  { label: 'Tarefas', href: '/tarefas', icon: <ListTodo aria-hidden="true" /> },
  { label: 'Atributos', href: '/atributos', icon: <Shapes aria-hidden="true" /> },
  { label: 'Histórico', href: '/historico', icon: <ChartLine aria-hidden="true" /> },
  { label: 'Ajustes', href: '/ajustes', icon: <Settings aria-hidden="true" /> },
];

const PRIMARY = '#3B82F6';

/** O PillNav renderiza links com `href`; o React Router usa `to`. */
function RouterLink({ href, ...props }) {
  return <Link to={href} {...props} />;
}

function currentHref(pathname) {
  const match = ITEMS.filter((item) => item.href !== '/' && pathname.startsWith(item.href));
  return match.length ? match[0].href : '/';
}

export default function Layout() {
  const { pathname } = useLocation();
  const { theme } = useTheme();

  return (
    <div className="shell">
      <header className="topbar">
        <PillNav
          logo={<Gamepad2 aria-hidden="true" />}
          logoAlt="Life Game - Painel"
          logoHref="/"
          items={ITEMS}
          activeHref={currentHref(pathname)}
          linkComponent={RouterLink}
          theme={theme === 'light' ? 'light' : 'dark'}
          itemStyle="pill"
          hoverEffect="fill"
          indicator="dot"
          highlightColor={PRIMARY}
          ariaLabel="Navegação principal"
        />
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
