import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { assetUrl } from '../api/client';
import { getIcon } from './icons';

// Desenhado em 2x para ficar nítido; o carrossel exibe em 220 x 275 px.
const W = 440;
const H = 550;

const PALETTE = {
  dark: { top: '#1c1c1f', bottom: '#0d0d0f', text: '#f4f4f5', muted: '#a1a1aa', track: '#2a2a2e' },
  light: { top: '#ffffff', bottom: '#eeeef1', text: '#18181b', muted: '#52525b', track: '#dcdce0' },
};

const MAX_NAME = 28;
const FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";

function escapeXml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function attributeSubtitle(attribute) {
  const base = `Nv. ${attribute.level} · ${attribute.xp_into_level} / ${attribute.xp_needed} XP`;
  return attribute.partner_name ? `${base} · com ${attribute.partner_name}` : base;
}

function iconMarkup(name, color, size, x, y) {
  const svg = renderToStaticMarkup(createElement(getIcon(name), { size, color, strokeWidth: 1.75 }));
  return svg.replace('<svg ', `<svg x="${x}" y="${y}" `);
}

/**
 * Imagem do cartão do atributo para o carrossel: a imagem enviada pelo usuário,
 * ou um SVG com ícone, nome, nível e barra de XP na cor do atributo.
 */
export function attributeCardSrc(attribute, theme = 'dark') {
  if (attribute.image_path) return assetUrl(attribute.image_path);

  const p = PALETTE[theme] ?? PALETTE.dark;
  const { color, name, level, xp_into_level: into, xp_needed: needed } = attribute;
  const pct = needed > 0 ? Math.min(1, Math.max(0, into / needed)) : 0;
  const barX = 48;
  const barW = W - barX * 2;
  // O nome encolhe para caber na largura do cartão; os muito longos são abreviados (a legenda mostra inteiro).
  const shown = name.length > MAX_NAME ? `${name.slice(0, MAX_NAME - 1)}…` : name;
  const fontSize = Math.min(46, Math.floor((W - 48) / (shown.length * 0.6)));

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${p.top}"/>
      <stop offset="1" stop-color="${p.bottom}"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.3" r="0.55">
      <stop offset="0" stop-color="${color}" stop-opacity="0.35"/>
      <stop offset="1" stop-color="${color}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="${W}" height="${H}" fill="url(#bg)"/>
  <rect width="${W}" height="${H}" fill="url(#glow)"/>
  <rect x="3" y="3" width="${W - 6}" height="${H - 6}" rx="22" fill="none" stroke="${color}" stroke-opacity="0.55" stroke-width="6"/>
  <circle cx="${W / 2}" cy="170" r="92" fill="${color}" fill-opacity="0.14" stroke="${color}" stroke-opacity="0.5" stroke-width="3"/>
  ${iconMarkup(attribute.icon, color, 104, W / 2 - 52, 118)}
  <text x="${W / 2}" y="328" text-anchor="middle" font-family="${FONT}" font-size="${fontSize}" font-weight="700" fill="${p.text}">${escapeXml(shown)}</text>
  <text x="${W / 2}" y="392" text-anchor="middle" font-family="${FONT}" font-size="40" font-weight="800" fill="${color}">Nv. ${level}</text>
  <rect x="${barX}" y="430" width="${barW}" height="18" rx="9" fill="${p.track}"/>
  <rect x="${barX}" y="430" width="${Math.max(pct > 0 ? 18 : 0, barW * pct)}" height="18" rx="9" fill="${color}"/>
  <text x="${W / 2}" y="494" text-anchor="middle" font-family="${FONT}" font-size="28" fill="${p.muted}">${into} / ${needed} XP</text>
</svg>`;

  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}
