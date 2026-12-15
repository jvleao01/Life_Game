import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { api } from '../api/client';
import Dashboard from '../pages/Dashboard';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

const attr = (id, name, color, icon) => ({
  id, name, color, icon, image_path: null, xp_total: 0, level: 1, xp_into_level: 0, xp_needed: 100, is_default: true,
});

const mente = { id: 4, name: 'Mente', color: '#A855F7', icon: 'BookOpen', image_path: null };
const task = (id, title, completed) => ({
  id, title, attribute_id: 4, xp: 20, recurrence_type: 'daily', weekdays: 0, due_date: null, icon: null,
  image_path: null, archived: false, attribute: mente, completed, xp_awarded: completed ? 21 : null,
});

const DASHBOARD = {
  user: { id: 1, username: 'jogador', display_name: 'Jogador', avatar_path: null, theme: 'dark', timezone: 'America/Sao_Paulo' },
  overall_level: 1,
  total_xp: 0,
  streak: 2,
  attributes: [attr(1, 'Saúde', '#EF4444', 'Dumbbell'), attr(4, 'Mente', '#A855F7', 'BookOpen')],
};

const TODAY = {
  date: '2026-12-14',
  streak: 2,
  multiplier: 1.1,
  tasks: [task(1, 'Ler 20 páginas', false), task(2, 'Meditar', true), task(3, 'Estudar inglês', false)],
};

const HISTORY = {
  completion_days: [0, 2, 0, 1, 3, 0, 1].map((count, i) => ({ date: `2026-12-${String(8 + i).padStart(2, '0')}`, count })),
  series: [],
};

function mockApi(today = TODAY) {
  api.mockImplementation((path) => {
    if (path === '/dashboard') return Promise.resolve(DASHBOARD);
    if (path === '/today') return Promise.resolve(today);
    if (path === '/history?days=7') return Promise.resolve(HISTORY);
    return Promise.reject(new Error(`inesperado: ${path}`));
  });
}

function renderDashboard() {
  return render(
    <MemoryRouter>
      <Dashboard />
    </MemoryRouter>,
  );
}

test('shows attributes in a circular carousel', async () => {
  mockApi();
  renderDashboard();
  const carousel = await screen.findByRole('region', { name: 'Atributos do personagem' });
  expect(within(carousel).getByRole('group', { name: 'Saúde, 1 de 2' })).toBeInTheDocument();
  expect(within(carousel).getByRole('group', { name: 'Mente, 2 de 2' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: /Gerenciar atributos/ })).toBeInTheDocument();
});

test('lists only the pending tasks of today', async () => {
  mockApi();
  renderDashboard();
  const card = await screen.findByRole('region', { name: 'Missões pendentes' });
  expect(within(card).getByText('Ler 20 páginas')).toBeInTheDocument();
  expect(within(card).getByText('Estudar inglês')).toBeInTheDocument();
  expect(within(card).queryByText('Meditar')).not.toBeInTheDocument();
  expect(within(card).getByText('1 de 3 concluídas')).toBeInTheDocument();
  expect(within(card).getByRole('link', { name: /Ir para Hoje/ })).toHaveAttribute('href', '/hoje');
});

test('pending card celebrates when everything is done', async () => {
  mockApi({ ...TODAY, tasks: [task(2, 'Meditar', true)] });
  renderDashboard();
  const card = await screen.findByRole('region', { name: 'Missões pendentes' });
  expect(within(card).getByText('Todas as missões de hoje concluídas')).toBeInTheDocument();
});

test('shows a weekly history summary next to the pending tasks', async () => {
  mockApi();
  renderDashboard();
  const card = await screen.findByRole('region', { name: 'Resumo da semana' });
  expect(within(card).getByText('4 de 7 dias ativos')).toBeInTheDocument();
  expect(within(card).getByText('7 tarefas concluídas')).toBeInTheDocument();
  expect(within(card).getByText('Sequência de 2 dias')).toBeInTheDocument();
  expect(within(card).getAllByTestId('week-bar')).toHaveLength(7);
  expect(card.closest('.dash-row')).toBe(screen.getByRole('region', { name: 'Missões pendentes' }).closest('.dash-row'));
});

test('carousel comes before the pending and summary cards', async () => {
  mockApi();
  renderDashboard();
  const carousel = await screen.findByRole('region', { name: 'Atributos do personagem' });
  const pending = screen.getByRole('region', { name: 'Missões pendentes' });
  // DOCUMENT_POSITION_FOLLOWING: o card vem depois do carrossel
  expect(carousel.compareDocumentPosition(pending) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
