import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { api } from '../api/client';
import Page from '../components/Page';
import Today from '../pages/Today';
import { animateMotion } from '../setupTests';

vi.mock('../api/client', () => ({ api: vi.fn(), assetUrl: (p) => p }));

test('animated: blocks start hidden to the right and the wrapper becomes visible', () => {
  animateMotion(true);
  const { container } = render(
    <Page>
      <header>A</header>
      <div>B</div>
    </Page>,
  );
  const wrapper = container.querySelector('.page-anim');
  expect(wrapper.style.visibility).toBe('visible');
  const first = wrapper.children[0];
  expect(Number(first.style.opacity)).toBeLessThan(1); // ainda entrando
  expect(first.style.transform).toContain('translate'); // vem deslocado no eixo x
});

test('page wrapper becomes visible and keeps its children accessible', () => {
  const { container } = render(
    <Page>
      <h1>Título</h1>
      <p>Conteúdo</p>
    </Page>,
  );
  const wrapper = container.querySelector('.page-anim');
  expect(wrapper).not.toBeNull();
  expect(wrapper.style.visibility).toBe('visible');
  expect(screen.getByRole('heading', { name: 'Título' })).toBeInTheDocument();
});

test('page blocks are direct children so they animate in turn', () => {
  const { container } = render(
    <Page>
      <header>A</header>
      <div>B</div>
    </Page>,
  );
  expect(container.querySelector('.page-anim').children).toHaveLength(2);
});

test('app pages use the animated page wrapper', async () => {
  api.mockResolvedValue({ date: '2026-12-14', streak: 0, multiplier: 1.05, tasks: [] });
  const { container } = render(
    <MemoryRouter>
      <Today />
    </MemoryRouter>,
  );
  await screen.findByText('Nenhuma missão para hoje');
  expect(container.querySelector('.page-anim')).not.toBeNull();
});
