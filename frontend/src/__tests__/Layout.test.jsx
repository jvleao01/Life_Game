import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Layout from '../components/Layout';

const LABELS = ['Painel', 'Hoje', 'Tarefas', 'Atributos', 'Histórico', 'Ajustes'];

function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Layout />
    </MemoryRouter>,
  );
}

const desktopNav = () => screen.getByRole('navigation', { name: 'Navegação principal' });
const mobileNav = () => screen.getByRole('navigation', { name: 'Navegação do celular' });

// No jsdom não há largura de tela, então o PillNav se recolhe no botão de menu.
test('desktop pill nav reveals every project page', async () => {
  renderAt('/');
  await userEvent.click(within(desktopNav()).getByRole('button', { name: 'Abrir menu' }));
  for (const label of LABELS) {
    expect(within(desktopNav()).getByRole('link', { name: label })).toBeInTheDocument();
  }
});

test('desktop pill nav marks the current page', async () => {
  renderAt('/tarefas');
  await userEvent.click(within(desktopNav()).getByRole('button', { name: 'Abrir menu' }));
  expect(within(desktopNav()).getByRole('link', { name: 'Tarefas' })).toHaveAttribute('aria-current', 'page');
  expect(within(desktopNav()).getByRole('link', { name: 'Painel' })).not.toHaveAttribute('aria-current');
});

test('mobile bottom bar lists every page with router paths', () => {
  renderAt('/');
  for (const label of LABELS) {
    expect(within(mobileNav()).getByRole('link', { name: label })).toBeInTheDocument();
  }
  expect(within(mobileNav()).getByRole('link', { name: 'Hoje' })).toHaveAttribute('href', '/hoje');
});

test('page content is wrapped in a fade-in container keyed by route', () => {
  const { container } = renderAt('/hoje');
  const page = container.querySelector('main .page-fade');
  expect(page).not.toBeNull();
  expect(page).toHaveAttribute('data-route', '/hoje');
});

test('mobile bottom bar is a pill nav with icons only', () => {
  renderAt('/');
  const nav = mobileNav();
  expect(nav).toHaveClass('pill-nav');
  for (const label of LABELS) {
    expect(within(nav).queryByText(label)).not.toBeInTheDocument();
  }
  expect(within(nav).queryByRole('button', { name: 'Abrir menu' })).not.toBeInTheDocument();
});

test('mobile bottom bar marks the current page', () => {
  renderAt('/historico');
  expect(within(mobileNav()).getByRole('link', { name: 'Histórico' })).toHaveAttribute('aria-current', 'page');
  expect(within(mobileNav()).getByRole('link', { name: 'Painel' })).not.toHaveAttribute('aria-current');
});
