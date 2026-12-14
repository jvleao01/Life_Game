import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { api } from '../api/client';
import History from '../pages/History';

vi.mock('../api/client', () => ({ api: vi.fn() }));

function history(days) {
  const out = { completion_days: [], series: [] };
  for (let i = 0; i < days; i++) {
    const date = `2026-12-${String(i + 1).padStart(2, '0')}`;
    out.completion_days.push({ date, count: i % 3 });
    out.series.push({ date, attributes: { 4: i * 10 } });
  }
  return out;
}

beforeEach(() => {
  api.mockImplementation((path) => {
    if (path === '/attributes') return Promise.resolve([{ id: 4, name: 'Mente', color: '#A855F7' }]);
    const days = Number(path.split('days=')[1]);
    return Promise.resolve(history(days));
  });
});

test('renders a cell per day', async () => {
  render(<History />);
  await screen.findAllByTestId('day-cell');
  expect(api).toHaveBeenCalledWith('/history?days=7');
  expect(screen.getAllByTestId('day-cell')).toHaveLength(7);
  await userEvent.click(screen.getByRole('button', { name: '30 dias' }));
  expect(api).toHaveBeenCalledWith('/history?days=30');
  expect(await screen.findAllByTestId('day-cell')).toHaveLength(30);
});

test('day cell describes completions', async () => {
  render(<History />);
  const cells = await screen.findAllByTestId('day-cell');
  expect(cells[1]).toHaveAttribute('title', '02/12: 1 tarefa');
  expect(cells[2]).toHaveAttribute('title', '03/12: 2 tarefas');
});
