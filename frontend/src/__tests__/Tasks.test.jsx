import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { api } from '../api/client';
import Tasks from '../pages/Tasks';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

const attributes = [
  { id: 4, name: 'Mente', color: '#A855F7', icon: 'BookOpen', image_path: null, is_default: true },
  { id: 5, name: 'Foco', color: '#22C55E', icon: 'Target', image_path: null, is_default: true },
];

function mockApi(tasks = []) {
  api.mockImplementation((path, opts) => {
    if (path === '/attributes') return Promise.resolve(attributes);
    if (path === '/tasks' && !opts) return Promise.resolve(tasks);
    if (path === '/tasks' && opts?.method === 'POST') return Promise.resolve({ id: 9, archived: false, ...opts.body });
    return Promise.resolve(null);
  });
}

async function openForm() {
  render(<Tasks />);
  await userEvent.click(await screen.findByRole('button', { name: 'Nova tarefa' }));
  const dialog = screen.getByRole('dialog');
  await userEvent.type(within(dialog).getByLabelText('Título'), 'Estudar inglês');
  return dialog;
}

test('creates weekly task', async () => {
  mockApi();
  const dialog = await openForm();
  await userEvent.click(within(dialog).getByRole('button', { name: 'Dias da semana' }));
  await userEvent.click(within(dialog).getByRole('button', { name: 'Seg' }));
  await userEvent.click(within(dialog).getByRole('button', { name: 'Qua' }));
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(api).toHaveBeenCalledWith('/tasks', {
    method: 'POST',
    body: expect.objectContaining({
      title: 'Estudar inglês',
      attribute_id: 4,
      recurrence_type: 'weekdays',
      weekdays: 5,
      xp: 10,
      due_date: null,
    }),
  });
});

test('blocks weekdays with none selected', async () => {
  mockApi();
  const dialog = await openForm();
  await userEvent.click(within(dialog).getByRole('button', { name: 'Dias da semana' }));
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(within(dialog).getByText('Escolha pelo menos um dia')).toBeInTheDocument();
  expect(api).not.toHaveBeenCalledWith('/tasks', expect.objectContaining({ method: 'POST' }));
});

test('xp suggestion buttons set xp', async () => {
  mockApi();
  const dialog = await openForm();
  await userEvent.click(within(dialog).getByRole('button', { name: '40 XP' }));
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(api).toHaveBeenCalledWith('/tasks', {
    method: 'POST',
    body: expect.objectContaining({ xp: 40, recurrence_type: 'daily' }),
  });
});

test('attribute is chosen by its icon, not a select', async () => {
  mockApi();
  const dialog = await openForm();
  expect(within(dialog).queryByRole('combobox')).not.toBeInTheDocument();
  const picker = within(dialog).getByRole('radiogroup', { name: 'Atributo' });
  expect(within(picker).getByRole('radio', { name: 'Mente' })).toHaveAttribute('aria-checked', 'true');
  await userEvent.click(within(picker).getByRole('radio', { name: 'Foco' }));
  expect(within(picker).getByRole('radio', { name: 'Foco' })).toHaveAttribute('aria-checked', 'true');
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(api).toHaveBeenCalledWith('/tasks', {
    method: 'POST',
    body: expect.objectContaining({ attribute_id: 5 }),
  });
});

test('lists tasks grouped by attribute', async () => {
  mockApi([
    { id: 1, title: 'Ler', attribute_id: 4, xp: 10, recurrence_type: 'daily', weekdays: 0, due_date: null },
    { id: 2, title: 'Trabalho focado', attribute_id: 5, xp: 20, recurrence_type: 'weekdays', weekdays: 31, due_date: null },
  ]);
  render(<Tasks />);
  const mente = await screen.findByRole('region', { name: 'Mente' });
  expect(within(mente).getByText('Ler')).toBeInTheDocument();
  const foco = screen.getByRole('region', { name: 'Foco' });
  expect(within(foco).getByText('Trabalho focado')).toBeInTheDocument();
  expect(within(foco).getByText(/Seg, Ter, Qua, Qui, Sex/)).toBeInTheDocument();
});
