import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { api } from '../api/client';
import Attributes from '../pages/Attributes';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

const base = { image_path: null, xp_total: 0, level: 1, xp_into_level: 0, xp_needed: 100 };
const attrs = [
  { ...base, id: 4, name: 'Mente', color: '#A855F7', icon: 'BookOpen', is_default: true },
  { ...base, id: 9, name: 'Finanças', color: '#123456', icon: 'Briefcase', is_default: false }, // fora da paleta
];

beforeEach(() => {
  api.mockImplementation((path, opts) => {
    if (path === '/attributes' && !opts) return Promise.resolve(attrs);
    return Promise.resolve({ ...base, id: 10, is_default: false, ...opts?.body });
  });
});

test('only custom attributes can be archived', async () => {
  render(<Attributes />);
  expect(await screen.findByText('Finanças')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Arquivar Mente' })).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Arquivar Finanças' })).toBeInTheDocument();
});

test('color is chosen from swatches, not a native color input', async () => {
  render(<Attributes />);
  await userEvent.click(await screen.findByRole('button', { name: 'Novo atributo' }));
  const dialog = screen.getByRole('dialog');
  expect(dialog.querySelector('input[type="color"]')).toBeNull();
  await userEvent.type(within(dialog).getByLabelText('Nome'), 'Finanças');
  const swatches = within(dialog).getByRole('radiogroup', { name: 'Cor' });
  await userEvent.click(within(swatches).getByRole('radio', { name: 'Esmeralda' }));
  expect(within(swatches).getByRole('radio', { name: 'Esmeralda' })).toHaveAttribute('aria-checked', 'true');
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(api).toHaveBeenCalledWith('/attributes', {
    method: 'POST',
    body: expect.objectContaining({ color: '#10B981' }),
  });
});

test('editing keeps a custom color that is not in the palette', async () => {
  render(<Attributes />);
  await userEvent.click(await screen.findByRole('button', { name: 'Editar Finanças' }));
  const swatches = within(screen.getByRole('dialog')).getByRole('radiogroup', { name: 'Cor' });
  expect(within(swatches).getByRole('radio', { name: 'Cor atual' })).toHaveAttribute('aria-checked', 'true');
});

test('creates attribute with name, color and icon', async () => {
  render(<Attributes />);
  await userEvent.click(await screen.findByRole('button', { name: 'Novo atributo' }));
  const dialog = screen.getByRole('dialog');
  await userEvent.type(within(dialog).getByLabelText('Nome'), 'Espiritualidade');
  await userEvent.click(within(dialog).getByRole('button', { name: 'Sun' }));
  await userEvent.click(within(dialog).getByRole('button', { name: 'Salvar' }));
  expect(api).toHaveBeenCalledWith('/attributes', {
    method: 'POST',
    body: expect.objectContaining({ name: 'Espiritualidade', icon: 'Sun', color: expect.stringMatching(/^#[0-9a-fA-F]{6}$/) }),
  });
});
