import { render, screen } from '@testing-library/react';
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

// No jsdom não há largura de tela, então o PillNav se recolhe no botão de menu.
test('menu button reveals every project page', async () => {
  renderAt('/');
  await userEvent.click(screen.getByRole('button', { name: 'Abrir menu' }));
  for (const label of LABELS) {
    expect(screen.getByRole('link', { name: label })).toBeInTheDocument();
  }
});

test('marks the current page', async () => {
  renderAt('/tarefas');
  await userEvent.click(screen.getByRole('button', { name: 'Abrir menu' }));
  expect(screen.getByRole('link', { name: 'Tarefas' })).toHaveAttribute('aria-current', 'page');
  expect(screen.getByRole('link', { name: 'Painel' })).not.toHaveAttribute('aria-current');
});

test('links point to the router paths', async () => {
  renderAt('/');
  await userEvent.click(screen.getByRole('button', { name: 'Abrir menu' }));
  expect(screen.getByRole('link', { name: 'Hoje' })).toHaveAttribute('href', '/hoje');
  expect(screen.getByRole('link', { name: 'Histórico' })).toHaveAttribute('href', '/historico');
});
