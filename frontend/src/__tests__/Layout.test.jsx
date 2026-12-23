import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import Layout from '../components/Layout';

// Desenha com WebGL/canvas, que não existem no jsdom: aqui fica só o conteúdo.
vi.mock('../components/GlassSurface/GlassSurface', () => ({ default: ({ children }) => children }));

const LABELS = ['Painel', 'Hoje', 'Calendário', 'Tarefas', 'Atributos', 'Histórico', 'Ajustes'];

function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Layout />
    </MemoryRouter>,
  );
}

const nav = () => screen.getByRole('navigation', { name: 'Navegação principal' });

test('a single menu lists every page, without a hamburger button', () => {
  renderAt('/');
  expect(screen.getAllByRole('navigation')).toHaveLength(1);
  expect(within(nav()).getAllByRole('link').map((a) => a.getAttribute('aria-label'))).toEqual(LABELS);
  expect(within(nav()).getByRole('link', { name: 'Hoje' })).toHaveAttribute('href', '/hoje');
  expect(within(nav()).queryByRole('button')).not.toBeInTheDocument();
});

test('menu marks only the current page', () => {
  renderAt('/historico');
  expect(within(nav()).getByRole('link', { name: 'Histórico' })).toHaveAttribute('aria-current', 'page');
  expect(within(nav()).getByRole('link', { name: 'Painel' })).not.toHaveAttribute('aria-current');
});

test('clicking an item moves the highlight to it', async () => {
  const { container } = renderAt('/');
  await userEvent.click(within(nav()).getByRole('link', { name: 'Tarefas' }));
  expect(within(nav()).getByRole('link', { name: 'Tarefas' })).toHaveAttribute('aria-current', 'page');
  expect(within(nav()).getByRole('link', { name: 'Painel' })).not.toHaveAttribute('aria-current');
  expect(container.querySelector('.dock__items').style.getPropertyValue('--dock-active')).toBe('3');
});
