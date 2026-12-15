import { vi } from 'vitest';
import { api, getToken, setToken } from '../api/client';

const reply = (status, data) => ({ status, ok: status < 400, json: () => Promise.resolve(data) });

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test('announces a slow server and clears the notice when it answers', async () => {
  vi.useFakeTimers();
  const seen = [];
  const listen = (e) => seen.push(e.detail);
  window.addEventListener('lg:slow', listen);
  let answer;
  vi.stubGlobal('fetch', () => new Promise((resolve) => { answer = resolve; }));
  const pending = api('/me');
  vi.advanceTimersByTime(3900);
  expect(seen).toEqual([]);
  vi.advanceTimersByTime(200);
  expect(seen).toEqual([true]);
  answer(reply(200, { ok: 1 }));
  await pending;
  expect(seen).toEqual([true, false]);
  window.removeEventListener('lg:slow', listen);
});

test('errors carry the http status and only 401 drops the token', async () => {
  setToken('t');
  vi.stubGlobal('fetch', () => Promise.resolve(reply(503, null)));
  await expect(api('/me')).rejects.toMatchObject({ status: 503 });
  expect(getToken()).toBe('t');
  vi.stubGlobal('fetch', () => Promise.resolve(reply(401, { detail: 'x' })));
  await expect(api('/me')).rejects.toMatchObject({ status: 401 });
  expect(getToken()).toBeNull();
});
