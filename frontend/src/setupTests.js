import '@testing-library/jest-dom/vitest';
import { afterEach } from 'vitest';
import { cleanup } from '@testing-library/react';

afterEach(() => {
  cleanup();
  localStorage.clear();
});

// ResizeObserver (usado pelo ActivityRibbon) não existe no jsdom.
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

// Por padrão os testes rodam com "reduzir movimento" ligado: as animações GSAP das páginas
// (AnimatedContent) no jsdom fazem o user-event perder o foco no meio da digitação.
// O caminho animado é testado em Page.test.jsx, que liga a animação com animateMotion().
let reduceMotion = true;
export function animateMotion(on = true) {
  reduceMotion = !on;
}
afterEach(() => {
  reduceMotion = true;
});

window.matchMedia = (query) => ({
  media: query,
  matches: String(query).includes('prefers-reduced-motion') ? reduceMotion : false,
  addEventListener() {},
  removeEventListener() {},
});
