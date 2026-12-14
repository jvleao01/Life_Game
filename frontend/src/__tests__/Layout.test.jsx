import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import Layout from '../components/Layout';

test('renders nav links', () => {
  render(
    <MemoryRouter>
      <Layout />
    </MemoryRouter>,
  );
  for (const label of ['Painel', 'Hoje', 'Tarefas', 'Histórico', 'Ajustes']) {
    expect(screen.getByRole('link', { name: label })).toBeInTheDocument();
  }
});
