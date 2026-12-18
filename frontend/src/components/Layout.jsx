import {
  CalendarCheck, CalendarDays, ChartLine, Gamepad2, LayoutDashboard, ListTodo, Settings, Shapes,
} from 'lucide-react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { useTheme } from '../context/ThemeContext';
import PillNav from './PillNav/PillNav';

const PAGES = [
  { label: 'Painel', href: '/', Icon: LayoutDashboard },
  { label: 'Hoje', href: '/hoje', Icon: CalendarCheck },
  { label: 'Calendário', href: '/calendario', Icon: CalendarDays },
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

// No celular: só ícones (o nome vai no aria-label, para leitores de tela).
const ICON_ITEMS = PAGES.map(({ label, href, Icon }) => ({
  label: '',
  ariaLabel: label,
  href,
  icon: <Icon aria-hidden="true" />,
}));

export default function Layout() {
  const { pathname } = useLocation();
  const { theme } = useTheme();
  const active = currentHref(pathname);
  // Mesma aparência nas duas barras.
  const shared = {
    activeHref: active,
    linkComponent: RouterLink,
    theme: theme === 'light' ? 'light' : 'dark',
    itemStyle: 'pill',
    hoverEffect: 'fill',
    indicator: 'dot',
    highlightColor: PRIMARY,
  };

  return (
    <div className="shell">
      <header className="topbar">
        <PillNav
          {...shared}
          logo={<Gamepad2 aria-hidden="true" />}
          logoAlt="Life Game - Painel"
          logoHref="/"
          items={PILL_ITEMS}
          ariaLabel="Navegação principal"
        />
      </header>
      <main className="content">
        {/* Cada página anima a própria entrada (componente Page / AnimatedContent). */}
        <Outlet />
      </main>
      <div className="bottom-dock">
        <PillNav
          {...shared}
          items={ICON_ITEMS}
          size="lg"
          collapse="never"
          ariaLabel="Navegação do celular"
          style={{ '--pn-x': '9px' }} /* 7 pílulas de 38px cabem em telas de 320px */
        />
      </div>
    </div>
  );
}
