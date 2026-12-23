import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { api, getToken, setToken } from '../api/client';
import App from '../App';
import { AuthProvider } from '../context/AuthContext';

// Desenha com WebGL/canvas, que não existem no jsdom: aqui fica só o conteúdo.
vi.mock('../components/GlassSurface/GlassSurface', () => ({ default: ({ children }) => children }));

vi.mock('../api/client', () => ({
  api: vi.fn(), setToken: vi.fn(), getToken: vi.fn(() => 'token-salvo'), assetUrl: (p) => p,
}));
vi.mock('../components/AppBackground', () => ({ default: () => null }));
vi.mock('../pages/Dashboard', () => ({ default: () => <h1>Painel aberto</h1> }));

const renderApp = () => render(<MemoryRouter><AuthProvider><App /></AuthProvider></MemoryRouter>);

test('a server outage keeps the session and offers a retry', async () => {
  api.mockRejectedValue(new Error('Não foi possível conectar ao servidor'));
  renderApp();
  const retry = await screen.findByRole('button', { name: 'Tentar de novo' });
  expect(setToken).not.toHaveBeenCalled();
  api.mockResolvedValue({ username: 'joao', theme: 'dark' });
  await userEvent.click(retry);
  expect(await screen.findByText('Painel aberto')).toBeInTheDocument();
});

test('an expired session goes to the login page', async () => {
  api.mockRejectedValue(Object.assign(new Error('Não autenticado'), { status: 401 }));
  renderApp();
  expect(await screen.findByRole('button', { name: 'Entrar' })).toBeInTheDocument();
});

test('shows the waking notice while the server is slow', async () => {
  getToken.mockReturnValue(null);
  renderApp();
  act(() => window.dispatchEvent(new CustomEvent('lg:slow', { detail: true })));
  expect(screen.getByText(/Acordando o servidor/)).toBeInTheDocument();
  act(() => window.dispatchEvent(new CustomEvent('lg:slow', { detail: false })));
  expect(screen.queryByText(/Acordando o servidor/)).not.toBeInTheDocument();
});
