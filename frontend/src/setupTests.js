import '@testing-library/jest-dom/vitest';
import { afterEach } from 'vitest';
import { cleanup } from '@testing-library/react';

afterEach(() => {
  cleanup();
  localStorage.clear();
});

// Recharts usa ResizeObserver, que não existe no jsdom.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// IntersectionObserver (usado pelo CircularCarousel) não existe no jsdom.
globalThis.IntersectionObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// Web Animations API (usada pelo PillNav) não existe no jsdom.
Element.prototype.animate ??= function animate() {
  return { cancel() {}, finish() {}, onfinish: null };
};
Element.prototype.getAnimations ??= () => [];

window.matchMedia ??= () => ({
  matches: false,
  addEventListener() {},
  removeEventListener() {},
});
