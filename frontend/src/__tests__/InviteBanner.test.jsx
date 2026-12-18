import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { api } from '../api/client';
import InviteBanner from '../components/InviteBanner';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

const invite = { id: 7, from_name: 'Joao', to_name: 'Maria', created_at: '2026-12-17T12:00:00Z' };
const state = (incoming) => ({ partner: null, attribute_id: null, incoming, outgoing: null });

test('accepting an invite calls the api and notifies', async () => {
  const onAccepted = vi.fn();
  api.mockImplementation((path, opts) => {
    if (path === '/partner' && !opts) return Promise.resolve(state([invite]));
    return Promise.resolve(state([]));
  });
  render(<InviteBanner onAccepted={onAccepted} />);
  expect(await screen.findByText('Joao quer compartilhar o Relacionamento')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Aceitar' }));
  expect(api).toHaveBeenCalledWith('/partner/invites/7/accept', { method: 'POST' });
  expect(onAccepted).toHaveBeenCalled();
});

test('declining removes the invite', async () => {
  api.mockImplementation((path, opts) => {
    if (path === '/partner' && !opts) return Promise.resolve(state([invite]));
    return Promise.resolve(null);
  });
  render(<InviteBanner />);
  await userEvent.click(await screen.findByRole('button', { name: 'Recusar' }));
  expect(api).toHaveBeenCalledWith('/partner/invites/7/decline', { method: 'POST' });
  expect(screen.queryByText('Joao quer compartilhar o Relacionamento')).not.toBeInTheDocument();
});

test('renders nothing without invites', async () => {
  api.mockResolvedValue(state([]));
  const { container } = render(<InviteBanner />);
  await vi.waitFor(() => expect(api).toHaveBeenCalled());
  expect(container).toBeEmptyDOMElement();
});
