import { ICONS } from '../lib/icons';

export default function IconPicker({ value, onChange, color = 'var(--primary)' }) {
  return (
    <div className="icon-picker" role="group" aria-label="Ícone">
      {Object.entries(ICONS).map(([name, Icon]) => (
        <button
          key={name}
          type="button"
          className="icon-picker__btn"
          aria-label={name}
          aria-pressed={value === name}
          onClick={() => onChange(name)}
          style={value === name ? { borderColor: color, color } : undefined}
        >
          <Icon size={20} aria-hidden="true" />
        </button>
      ))}
    </div>
  );
}
