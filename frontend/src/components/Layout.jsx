import { CalendarCheck, CalendarDays, ChartLine, LayoutDashboard, ListTodo, Settings, Shapes } from 'lucide-react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import GlassSurface from './GlassSurface/GlassSurface';

const PAGES = [
  { label: 'Painel', href: '/', Icon: LayoutDashboard },
  { label: 'Hoje', href: '/hoje', Icon: CalendarCheck },
  { label: 'Calendário', href: '/calendario', Icon: CalendarDays },
  { label: 'Tarefas', href: '/tarefas', Icon: ListTodo },
  { label: 'Atributos', href: '/atributos', Icon: Shapes },
  { label: 'Histórico', href: '/historico', Icon: ChartLine },
  { label: 'Ajustes', href: '/ajustes', Icon: Settings },
];

function currentIndex(pathname) {
  const match = PAGES.findIndex((page) => page.href !== '/' && pathname.startsWith(page.href));
  return Math.max(0, match);
}

export default function Layout() {
  const { pathname } = useLocation();
  const active = currentIndex(pathname);

  return (
    <div className="shell">
      <main className="content">
        {/* Cada página anima a própria entrada (componente Page / AnimatedContent). */}
        <Outlet />
      </main>
      <nav className="dock" aria-label="Navegação principal">
        {/* O tamanho vem do CSS (.dock__bar), que muda entre celular e desktop.
            intro={false}: os itens aparecem na hora, sem esperar o vidro ser preparado. */}
        <div className="dock__bar">
          <GlassSurface width="100%" height="100%" borderRadius={34} intro={false}>
            <div className="dock__items" style={{ '--dock-count': PAGES.length, '--dock-active': active }}>
              <span className="dock__pill" aria-hidden="true" />
              {PAGES.map(({ label, href, Icon }, i) => (
                <Link
                  key={href}
                  to={href}
                  className="dock__item"
                  aria-label={label}
                  aria-current={i === active ? 'page' : undefined}
                  draggable={false}
                >
                  <Icon aria-hidden="true" />
                  {/* Escondido no celular pelo CSS; o nome continua no aria-label. */}
                  <span className="dock__label">{label}</span>
                </Link>
              ))}
            </div>
          </GlassSurface>
        </div>
      </nav>
    </div>
  );
}
