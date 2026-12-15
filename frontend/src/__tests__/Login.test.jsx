import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { api } from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import Login from '../pages/Login';

vi.mock('../api/client', () => ({ api: vi.fn(), setToken: vi.fn(), getToken: vi.fn(() => null) }));

function renderLogin() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <Login />
      </AuthProvider>
    </MemoryRouter>,
  );
}

test('submits credentials', async () => {
  api.mockImplementation((path) =>
    Promise.resolve(path === '/auth/login' ? { access_token: 't' } : { username: 'joao', theme: 'dark' }),
  );
  renderLogin();
  await userEvent.type(screen.getByLabelText('Usuário'), 'joao');
  await userEvent.type(screen.getByLabelText('Senha'), 'segredo123');
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }));
  expect(api).toHaveBeenCalledWith('/auth/login', {
    method: 'POST',
    body: { username: 'joao', password: 'segredo123' },
  });
});

test('shows api error', async () => {
  api.mockRejectedValue(new Error('Usuário ou senha inválidos'));
  renderLogin();
  await userEvent.type(screen.getByLabelText('Usuário'), 'joao');
  await userEvent.type(screen.getByLabelText('Senha'), 'errada');
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }));
  expect(await screen.findByText('Usuário ou senha inválidos')).toBeInTheDocument();
});

test('login page uses the animated page wrapper', () => {
  const { container } = renderLogin();
  expect(container.querySelector('.page-anim')).not.toBeNull();
});

test('switches to register mode', async () => {
  renderLogin();
  await userEvent.click(screen.getByRole('button', { name: 'Criar conta' }));
  expect(screen.getByLabelText('Nome de exibição')).toBeInTheDocument();
});
