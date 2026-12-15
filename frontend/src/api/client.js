export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8010';
const TOKEN_KEY = 'lg_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

/** URL pública de uma imagem enviada (caminhos /uploads/... vêm do backend). */
export function assetUrl(path) {
  if (!path) return null;
  return path.startsWith('http') ? path : `${API_URL}${path}`;
}

const SLOW_AFTER_MS = 4000;
let slowRequests = 0;

function changeSlow(delta) {
  slowRequests += delta;
  window.dispatchEvent(new CustomEvent('lg:slow', { detail: slowRequests > 0 }));
}

/** fetch que avisa (evento lg:slow) quando o servidor demora a responder. */
async function fetchWithNotice(url, options) {
  let slow = false;
  const timer = setTimeout(() => {
    slow = true;
    changeSlow(1);
  }, SLOW_AFTER_MS);
  try {
    return await fetch(url, options);
  } finally {
    clearTimeout(timer);
    if (slow) changeSlow(-1);
  }
}

function errorMessage(data, status) {
  if (typeof data?.detail === 'string') return data.detail;
  if (Array.isArray(data?.detail)) return data.detail[0]?.msg?.replace(/^Value error, /, '') ?? 'Dados inválidos';
  return `Erro ${status}`;
}

/**
 * Chamada à API com JWT.
 * @param {string} path
 * @param {{method?: string, body?: any, form?: FormData}} [options]
 */
export async function api(path, { method = 'GET', body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetchWithNotice(`${API_URL}${path}`, { method, headers, body: payload });
  } catch {
    throw new Error('Não foi possível conectar ao servidor');
  }

  if (response.status === 401 && token) {
    setToken(null);
    window.dispatchEvent(new Event('lg:logout'));
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw Object.assign(new Error(errorMessage(data, response.status)), { status: response.status });
  }
  return data;
}
