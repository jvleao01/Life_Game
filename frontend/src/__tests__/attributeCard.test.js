import { vi } from 'vitest';
import { attributeCardSrc, attributeSubtitle } from '../lib/attributeCard';

vi.mock('../api/client', () => ({ assetUrl: (p) => `http://api${p}` }));

const mente = {
  id: 4,
  name: 'Mente',
  color: '#A855F7',
  icon: 'BookOpen',
  image_path: null,
  level: 3,
  xp_into_level: 40,
  xp_needed: 520,
};

const decode = (src) => decodeURIComponent(src.replace(/^data:image\/svg\+xml;charset=utf-8,/, ''));

test('generates an svg card with name, level, xp and color', () => {
  const src = attributeCardSrc(mente, 'dark');
  expect(src.startsWith('data:image/svg+xml')).toBe(true);
  const svg = decode(src);
  expect(svg).toContain('Mente');
  expect(svg).toContain('Nv. 3');
  expect(svg).toContain('40 / 520 XP');
  expect(svg).toContain('#A855F7');
  expect(svg).toContain('<svg x='); // ícone lucide embutido
});

test('escapes xml characters in the name', () => {
  const svg = decode(attributeCardSrc({ ...mente, name: 'Corpo & <Mente>' }, 'dark'));
  expect(svg).toContain('Corpo &amp; &lt;Mente&gt;');
});

test('light theme uses a light background', () => {
  expect(decode(attributeCardSrc(mente, 'light'))).toContain('#ffffff');
});

test('uploaded image is used as the card', () => {
  expect(attributeCardSrc({ ...mente, image_path: '/uploads/a.png' }, 'dark')).toBe('http://api/uploads/a.png');
});

test('subtitle summarizes level and xp', () => {
  expect(attributeSubtitle(mente)).toBe('Nv. 3 · 40 / 520 XP');
});

test('long names shrink to fit inside the card', () => {
  const size = (name) => {
    const svg = decode(attributeCardSrc({ ...mente, name }, 'dark'));
    return Number(svg.match(/font-size="([\d.]+)" font-weight="700"/)[1]);
  };
  expect(size('Mente')).toBe(46);
  for (const name of ['Relacionamento', 'Espiritualidade e Fé', 'Organização da casa nova']) {
    expect(size(name) * name.length * 0.6).toBeLessThanOrEqual(392); // 440 menos as bordas
  }
});

test('very long names are shortened on the card', () => {
  const svg = decode(attributeCardSrc({ ...mente, name: 'A'.repeat(50) }, 'dark'));
  expect(svg).toContain(`${'A'.repeat(27)}…`);
  expect(svg).not.toContain('A'.repeat(28));
});

test('subtitle of a shared attribute names the partner', () => {
  expect(attributeSubtitle({ ...mente, partner_name: 'Maria' })).toBe('Nv. 3 · 40 / 520 XP · com Maria');
});
