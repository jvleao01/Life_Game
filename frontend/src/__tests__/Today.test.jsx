import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { api } from '../api/client';
import Today from '../pages/Today';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

const attribute = { id: 4, name: 'Mente', color: '#A855F7', icon: 'BookOpen', image_path: null };
const task = {
  id: 1,
  title: 'Ler 20 páginas',
  attribute_id: 4,
  xp: 20,
  recurrence_type: 'daily',
  weekdays: 0,
  due_date: null,
  icon: null,
  image_path: null,
  archived: false,
  attribute,
  completed: false,
  xp_awarded: null,
};

function renderToday() {
  return render(
    <MemoryRouter>
      <Today />
    </MemoryRouter>,
  );
}

test('completing shows xp toast', async () => {
  api.mockImplementation((path, opts) => {
    if (path === '/today') return Promise.resolve({ date: '2026-12-14', streak: 0, multiplier: 1.05, tasks: [task] });
    if (path === '/today/1/complete' && opts?.method === 'POST') {
      return Promise.resolve({ xp_awarded: 21, attribute: { ...attribute, xp_total: 21 } });
    }
    return Promise.reject(new Error('inesperado'));
  });
  renderToday();
  await userEvent.click(await screen.findByRole('checkbox', { name: 'Ler 20 páginas' }));
  expect(api).toHaveBeenCalledWith('/today/1/complete', { method: 'POST' });
  expect(await screen.findByText('+21 XP')).toBeInTheDocument();
  expect(screen.getByRole('checkbox', { name: 'Ler 20 páginas' })).toBeChecked();
});

test('unchecking undoes completion', async () => {
  api.mockImplementation((path, opts) => {
    if (path === '/today') {
      return Promise.resolve({
        date: '2026-12-14',
        streak: 1,
        multiplier: 1.05,
        tasks: [{ ...task, completed: true, xp_awarded: 21 }],
      });
    }
    if (opts?.method === 'DELETE') return Promise.resolve({ attribute });
    return Promise.reject(new Error('inesperado'));
  });
  renderToday();
  await userEvent.click(await screen.findByRole('checkbox', { name: 'Ler 20 páginas' }));
  expect(api).toHaveBeenCalledWith('/today/1/complete', { method: 'DELETE' });
  expect(screen.getByRole('checkbox', { name: 'Ler 20 páginas' })).not.toBeChecked();
});

test('empty state', async () => {
  api.mockResolvedValue({ date: '2026-12-14', streak: 0, multiplier: 1.05, tasks: [] });
  renderToday();
  expect(await screen.findByText('Nenhuma missão para hoje')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Criar tarefa' })).toBeInTheDocument();
});

test('shows api error inline', async () => {
  api.mockImplementation((path) =>
    path === '/today'
      ? Promise.resolve({ date: '2026-12-14', streak: 0, multiplier: 1.05, tasks: [task] })
      : Promise.reject(new Error('Tarefa já concluída hoje')),
  );
  renderToday();
  await userEvent.click(await screen.findByRole('checkbox', { name: 'Ler 20 páginas' }));
  expect(await screen.findByText('Tarefa já concluída hoje')).toBeInTheDocument();
});

test('partner task shows who asked', async () => {
  api.mockImplementation((path) => {
    if (path === '/today') {
      return Promise.resolve({
        date: '2026-12-14', streak: 0, multiplier: 1.05, partner_name: 'Maria',
        tasks: [{ ...task, mode: 'partner', requested_by: 'Maria', my_mark: false, partner_mark: false }],
      });
    }
    return Promise.reject(new Error('inesperado'));
  });
  renderToday();
  expect(await screen.findByText(/pedida por Maria/)).toBeInTheDocument();
});

test('together task waits for the partner', async () => {
  api.mockImplementation((path, opts) => {
    if (path === '/today' && !opts) {
      return Promise.resolve({
        date: '2026-12-14', streak: 0, multiplier: 1.05, partner_name: 'Maria',
        tasks: [{ ...task, mode: 'together', requested_by: null, my_mark: false, partner_mark: false }],
      });
    }
    if (path === '/today/1/complete' && opts?.method === 'POST') {
      return Promise.resolve({ xp_awarded: null, waiting: true, attribute });
    }
    return Promise.reject(new Error('inesperado'));
  });
  renderToday();
  await userEvent.click(await screen.findByRole('checkbox', { name: 'Ler 20 páginas' }));
  expect(screen.getByRole('checkbox', { name: 'Ler 20 páginas' })).toBeChecked();
  expect(await screen.findByText(/aguardando Maria/)).toBeInTheDocument();
  expect(screen.queryByText(/^\+\d+ XP$/)).not.toBeInTheDocument();
});

test('together task shows partner already did it', async () => {
  api.mockResolvedValue({
    date: '2026-12-14', streak: 0, multiplier: 1.05, partner_name: 'Maria',
    tasks: [{ ...task, mode: 'together', requested_by: null, my_mark: false, partner_mark: true }],
  });
  renderToday();
  expect(await screen.findByText(/Maria já fez/)).toBeInTheDocument();
});
