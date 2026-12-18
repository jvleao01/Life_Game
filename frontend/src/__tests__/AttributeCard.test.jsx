import { render, screen } from '@testing-library/react';
import AttributeCard from '../components/AttributeCard';

const mente = {
  id: 4,
  name: 'Mente',
  color: '#A855F7',
  icon: 'BookOpen',
  image_path: null,
  xp_total: 423,
  level: 3,
  xp_into_level: 40,
  xp_needed: 520,
  is_default: true,
};

test('shows level and progress', () => {
  render(<AttributeCard attribute={mente} />);
  expect(screen.getByText('Mente')).toBeInTheDocument();
  expect(screen.getByText('Nv. 3')).toBeInTheDocument();
  expect(screen.getByText('40 / 520 XP')).toBeInTheDocument();
  const bar = screen.getByRole('progressbar');
  expect(bar).toHaveAttribute('aria-valuenow', '40');
  expect(bar).toHaveAttribute('aria-valuemax', '520');
});

test('uses image when attribute has one', () => {
  render(<AttributeCard attribute={{ ...mente, image_path: '/uploads/x.png' }} />);
  expect(screen.getByRole('img', { name: 'Mente' })).toHaveAttribute('src', expect.stringContaining('/uploads/x.png'));
});

test('shared attribute shows the partner name', () => {
  render(<AttributeCard attribute={{ ...mente, shared: true, partner_name: 'Maria' }} />);
  expect(screen.getByText('com Maria')).toBeInTheDocument();
});
