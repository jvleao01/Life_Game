import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { api } from '../api/client';
import Dashboard from '../pages/Dashboard';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

const attr = (id, name, color, icon) => ({
  id, name, color, icon, image_path: null, xp_total: 0, level: 1, xp_into_level: 0, xp_needed: 100, is_default: true,
});

beforeEach(() => {
  api.mockResolvedValue({
    user: { id: 1, username: 'jogador', display_name: 'Jogador', avatar_path: null, theme: 'dark', timezone: 'America/Sao_Paulo' },
    overall_level: 1,
    total_xp: 0,
    streak: 0,
    attributes: [attr(1, 'Saúde', '#EF4444', 'Dumbbell'), attr(4, 'Mente', '#A855F7', 'BookOpen')],
  });
});

test('shows attributes in a circular carousel', async () => {
  render(
    <MemoryRouter>
      <Dashboard />
    </MemoryRouter>,
  );
  const carousel = await screen.findByRole('region', { name: 'Atributos do personagem' });
  expect(within(carousel).getByRole('group', { name: 'Saúde, 1 de 2' })).toBeInTheDocument();
  expect(within(carousel).getByRole('group', { name: 'Mente, 2 de 2' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: /Gerenciar atributos/ })).toBeInTheDocument();
});
