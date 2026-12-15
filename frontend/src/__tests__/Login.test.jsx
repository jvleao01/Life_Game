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

async function fillRegister() {
  await userEvent.click(screen.getByRole('button', { name: 'Criar conta' }));
  await userEvent.type(screen.getByLabelText('Usuário'), 'ana');
  await userEvent.type(screen.getByLabelText('Nome de exibição'), 'Ana');
  await userEvent.type(screen.getByLabelText('Senha'), 'segredo123');
}

test('asks for the invite code when the site requires it', async () => {
  api.mockImplementation((path) =>
    Promise.resolve(path === '/auth/config' ? { invite_required: true } : { access_token: 't' }));
  renderLogin();
  await fillRegister();
  await userEvent.type(await screen.findByLabelText('Código de convite'), 'nosso');
  await userEvent.click(screen.getByRole('button', { name: 'Criar personagem' }));
  expect(api).toHaveBeenCalledWith('/auth/register', {
    method: 'POST',
    body: { username: 'ana', password: 'segredo123', display_name: 'Ana', invite_code: 'nosso' },
  });
});

test('reveals the invite field if the server refuses the registration', async () => {
  api.mockImplementation((path) => Promise.reject(path === '/auth/config'
    ? new Error('fora do ar')
    : Object.assign(new Error('Código de convite inválido'), { status: 403 })));
  renderLogin();
  await fillRegister();
  expect(screen.queryByLabelText('Código de convite')).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Criar personagem' }));
  expect(await screen.findByLabelText('Código de convite')).toBeInTheDocument();
});
