import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { api } from '../api/client';
import Calendar from '../pages/Calendar';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

function month(iso, { hasPartner = true, extra = {} } = {}) {
  const [y, m] = iso.split('-').map(Number);
  const count = new Date(y, m, 0).getDate();
  const days = Array.from({ length: count }, (_, i) => {
    const date = `${iso}-${String(i + 1).padStart(2, '0')}`;
    return { date, tasks: extra[date] ?? [] };
  });
  return { month: iso, has_partner: hasPartner, couple_attribute_id: hasPartner ? 9 : null, days };
}

const jantar = { id: 3, title: 'Jantar', mode: 'date', color: '#EC4899', due_time: '20:00', completed: false };
const ler = { id: 4, title: 'Ler', mode: 'self', color: '#A855F7', due_time: null, completed: false };

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date(2026, 11, 17, 12));
});
afterEach(() => vi.useRealTimers());

function mockMonths(options) {
  api.mockImplementation((path, opts) => {
    if (opts?.method === 'POST') return Promise.resolve({ id: 10 });
    const iso = path.split('month=')[1];
    return Promise.resolve(month(iso, options));
  });
}

test('loads the current month and navigates', async () => {
  mockMonths();
  render(<Calendar />);
  expect(await screen.findByRole('heading', { name: 'Dezembro de 2026' })).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith('/calendar?month=2026-12');
  await userEvent.click(screen.getByRole('button', { name: 'Próximo mês' }));
  expect(await screen.findByRole('heading', { name: 'Janeiro de 2027' })).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith('/calendar?month=2027-01');
});

test('dates show by name and the day lists its tasks', async () => {
  mockMonths({ extra: { '2026-12-24': [jantar, ler] } });
  render(<Calendar />);
  const day24 = await screen.findByRole('button', { name: '24 de dezembro, 2 tarefas' });
  expect(within(day24).getByText('Jantar')).toBeInTheDocument();
  await userEvent.click(day24);
  const panel = screen.getByRole('region', { name: /24 de dezembro/ });
  expect(within(panel).getByText('Jantar')).toBeInTheDocument();
  expect(within(panel).getByText(/20:00/)).toBeInTheDocument();
  expect(within(panel).getByText('Ler')).toBeInTheDocument();
});

test('no date button without a partner', async () => {
  mockMonths({ hasPartner: false });
  render(<Calendar />);
  await screen.findByRole('heading', { name: 'Dezembro de 2026' });
  expect(screen.queryByRole('button', { name: 'Marcar encontro' })).not.toBeInTheDocument();
});

test('schedules a date on the selected day', async () => {
  mockMonths();
  render(<Calendar />);
  await userEvent.click(await screen.findByRole('button', { name: '24 de dezembro, 0 tarefas' }));
  await userEvent.click(screen.getByRole('button', { name: 'Marcar encontro' }));
  const dialog = screen.getByRole('dialog');
  expect(within(dialog).getByLabelText('Data')).toHaveValue('2026-12-24');
  await userEvent.type(within(dialog).getByLabelText('Título'), 'Cinema');
  await userEvent.type(within(dialog).getByLabelText('Hora (opcional)'), '19:30');
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(api).toHaveBeenCalledWith('/tasks', {
    method: 'POST',
    body: {
      title: 'Cinema',
      attribute_id: 9,
      xp: 20,
      recurrence_type: 'once',
      weekdays: 0,
      due_date: '2026-12-24',
      due_time: '19:30',
      mode: 'date',
    },
  });
});

test('changing month selects its first day', async () => {
  mockMonths();
  render(<Calendar />);
  await screen.findByRole('heading', { name: 'Dezembro de 2026' });
  await userEvent.click(screen.getByRole('button', { name: 'Próximo mês' }));
  expect(await screen.findByRole('region', { name: 'Tarefas de 1 de janeiro' })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Marcar encontro' })).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Mês anterior' }));
  expect(await screen.findByRole('region', { name: 'Tarefas de 17 de dezembro' })).toBeInTheDocument();
});

test('scheduling in another month moves the calendar there', async () => {
  mockMonths();
  render(<Calendar />);
  await screen.findByRole('heading', { name: 'Dezembro de 2026' });
  await userEvent.click(screen.getByRole('button', { name: 'Marcar encontro' }));
  const dialog = screen.getByRole('dialog');
  const dateInput = within(dialog).getByLabelText('Data');
  await userEvent.clear(dateInput);
  await userEvent.type(dateInput, '2027-02-14');
  await userEvent.type(within(dialog).getByLabelText('Título'), 'Viagem');
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(await screen.findByRole('heading', { name: 'Fevereiro de 2027' })).toBeInTheDocument();
  expect(await screen.findByRole('region', { name: 'Tarefas de 14 de fevereiro' })).toBeInTheDocument();
});
