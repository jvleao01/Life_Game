import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { api } from '../api/client';
import PartnerPanel from '../components/PartnerPanel';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

const empty = { partner: null, attribute_id: null, incoming: [], outgoing: null };

afterEach(() => vi.restoreAllMocks());

test('sends an invite by username', async () => {
  const onChange = vi.fn();
  api.mockImplementation((path, opts) => {
    if (path === '/partner' && !opts) return Promise.resolve(empty);
    return Promise.resolve({ id: 7, from_name: 'Joao', to_name: 'Maria' });
  });
  render(<PartnerPanel onChange={onChange} />);
  await userEvent.type(await screen.findByLabelText('Nome de usuário do parceiro(a)'), 'maria');
  await userEvent.click(screen.getByRole('button', { name: 'Convidar' }));
  expect(api).toHaveBeenCalledWith('/partner/invite', { method: 'POST', body: { username: 'maria' } });
  expect(onChange).toHaveBeenCalled();
});

test('shows pending invite and cancels it', async () => {
  api.mockImplementation((path, opts) => {
    if (path === '/partner' && !opts) {
      return Promise.resolve({ ...empty, outgoing: { id: 7, from_name: 'Joao', to_name: 'Maria' } });
    }
    return Promise.resolve(null);
  });
  render(<PartnerPanel />);
  expect(await screen.findByText('Convite enviado para Maria')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Cancelar convite' }));
  expect(api).toHaveBeenCalledWith('/partner/invites/7/cancel', { method: 'POST' });
});

test('ends the partnership after confirming', async () => {
  vi.spyOn(window, 'confirm').mockReturnValue(true);
  api.mockImplementation((path, opts) => {
    if (path === '/partner' && !opts) {
      return Promise.resolve({ ...empty, partner: { id: 2, display_name: 'Maria', avatar_path: null }, attribute_id: 9 });
    }
    return Promise.resolve(null);
  });
  render(<PartnerPanel />);
  expect(await screen.findByText('Compartilhando o Relacionamento com Maria')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Encerrar parceria' }));
  expect(window.confirm).toHaveBeenCalledWith('Encerrar a parceria? Cada um fica com uma cópia do atributo.');
  expect(api).toHaveBeenCalledWith('/partner', { method: 'DELETE' });
});

test('shows api errors', async () => {
  api.mockImplementation((path, opts) => {
    if (path === '/partner' && !opts) return Promise.resolve(empty);
    return Promise.reject(new Error('Essa pessoa já tem um parceiro(a)'));
  });
  render(<PartnerPanel />);
  await userEvent.type(await screen.findByLabelText('Nome de usuário do parceiro(a)'), 'ana');
  await userEvent.click(screen.getByRole('button', { name: 'Convidar' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Essa pessoa já tem um parceiro(a)');
});
