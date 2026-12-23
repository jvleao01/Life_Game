import { render, screen, waitFor } from '@testing-library/react';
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
    out.series.push({ date, attributes: { 4: i * 10, 5: i * 5 } });
  }
  return out;
}

beforeEach(() => {
  api.mockImplementation((path) => {
    if (path === '/attributes') return Promise.resolve([
        { id: 4, name: 'Mente', color: '#A855F7' },
        { id: 5, name: 'Corpo', color: '#22C55E' },
      ]);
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

test('chart draws every attribute and starts on the latest day', async () => {
  const { container } = render(<History />);
  const slider = await screen.findByRole('slider', { name: 'Evolução de XP' });
  expect(container.querySelectorAll('[data-curve]')).toHaveLength(2);
  expect(slider).toHaveAttribute('aria-valuetext', '07/12, 90 XP · total; Mente 60; Corpo 30');
});

test('scrubbing updates the value of every attribute', async () => {
  render(<History />);
  const slider = await screen.findByRole('slider');
  slider.focus();
  await userEvent.keyboard('{ArrowLeft}');
  expect(slider).toHaveAttribute('aria-valuetext', '06/12, 75 XP · total; Mente 50; Corpo 25');
  expect(screen.getByRole('button', { name: /Mente/ })).toHaveTextContent('50');
  expect(screen.getByRole('button', { name: /Corpo/ })).toHaveTextContent('25');
});

test('legend highlights one attribute and toggles back to the total', async () => {
  const { container } = render(<History />);
  const slider = await screen.findByRole('slider');
  const mente = screen.getByRole('button', { name: /Mente/ });
  await userEvent.click(mente);
  expect(mente).toHaveAttribute('aria-pressed', 'true');
  expect(slider).toHaveAttribute('aria-valuetext', '07/12, 60 XP · Mente');
  expect(container.querySelectorAll('[data-curve]')).toHaveLength(2);
  await userEvent.click(mente);
  expect(slider).toHaveAttribute('aria-valuetext', expect.stringContaining('90 XP · total'));
});

test('changing the period moves the cursor to the latest day', async () => {
  render(<History />);
  const slider = await screen.findByRole('slider');
  await userEvent.click(screen.getByRole('button', { name: '30 dias' }));
  await waitFor(() => expect(slider).toHaveAttribute('aria-valuemax', '29'));
  expect(slider).toHaveAttribute('aria-valuenow', '29');
});
