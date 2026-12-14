import {
  CalendarCheck, ChartLine, Gamepad2, LayoutDashboard, ListTodo, Settings, Shapes,
} from 'lucide-react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { useTheme } from '../context/ThemeContext';
import PillNav from './PillNav/PillNav';

const PAGES = [
  { label: 'Painel', href: '/', Icon: LayoutDashboard },
  { label: 'Hoje', href: '/hoje', Icon: CalendarCheck },
  { label: 'Tarefas', href: '/tarefas', Icon: ListTodo },
  { label: 'Atributos', href: '/atributos', Icon: Shapes },
  { label: 'Histórico', href: '/historico', Icon: ChartLine },
  { label: 'Ajustes', href: '/ajustes', Icon: Settings },
];

const PILL_ITEMS = PAGES.map(({ label, href, Icon }) => ({ label, href, icon: <Icon aria-hidden="true" /> }));

const PRIMARY = '#3B82F6';

/** O PillNav renderiza links com `href`; o React Router usa `to`. */
function RouterLink({ href, ...props }) {
  return <Link to={href} {...props} />;
}

function currentHref(pathname) {
  const match = PAGES.find((page) => page.href !== '/' && pathname.startsWith(page.href));
  return match ? match.href : '/';
}

/** Barra fixa no rodapé, usada só no celular (o CSS esconde no computador). */
function BottomNav({ active }) {
  return (
    <nav className="bottom-nav" aria-label="Navegação do celular">
      {PAGES.map(({ label, href, Icon }) => (
        <Link
          key={href}
          to={href}
          className="bottom-nav__link"
          aria-current={href === active ? 'page' : undefined}
        >
          <Icon size={22} aria-hidden="true" />
          <span>{label}</span>
        </Link>
      ))}
    </nav>
  );
}

export default function Layout() {
  const { pathname } = useLocation();
  const { theme } = useTheme();
  const active = currentHref(pathname);

  return (
    <div className="shell">
      <header className="topbar">
        <PillNav
          logo={<Gamepad2 aria-hidden="true" />}
          logoAlt="Life Game - Painel"
          logoHref="/"
          items={PILL_ITEMS}
          activeHref={active}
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
      <BottomNav active={active} />
    </div>
  );
}
