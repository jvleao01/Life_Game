import { Check } from 'lucide-react';

// Paleta de cores para atributos (inclui as 6 cores dos atributos padrão).
export const PALETTE = [
  ['Vermelho', '#EF4444'],
  ['Laranja', '#F97316'],
  ['Âmbar', '#F59E0B'],
  ['Amarelo', '#EAB308'],
  ['Lima', '#84CC16'],
  ['Verde', '#22C55E'],
  ['Esmeralda', '#10B981'],
  ['Turquesa', '#14B8A6'],
  ['Ciano', '#06B6D4'],
  ['Azul-céu', '#0EA5E9'],
  ['Azul', '#3B82F6'],
  ['Índigo', '#6366F1'],
  ['Violeta', '#8B5CF6'],
  ['Roxo', '#A855F7'],
  ['Fúcsia', '#D946EF'],
  ['Rosa', '#EC4899'],
];

const same = (a, b) => a?.toUpperCase() === b?.toUpperCase();

/** Escolha de cor por amostras. Uma cor fora da paleta (atributo antigo) aparece como "Cor atual". */
export default function ColorPicker({ value, onChange }) {
  const options = PALETTE.some(([, hex]) => same(hex, value)) ? PALETTE : [['Cor atual', value], ...PALETTE];
  return (
    <div className="color-picker" role="radiogroup" aria-label="Cor">
      {options.map(([name, hex]) => {
        const selected = same(hex, value);
        return (
          <button
            key={`${name}-${hex}`}
            type="button"
            role="radio"
            aria-checked={selected}
            aria-label={name}
            title={name}
            className="color-picker__swatch"
            style={{ background: hex }}
            onClick={() => onChange(hex)}
          >
            {selected && <Check size={18} aria-hidden="true" />}
          </button>
        );
      })}
    </div>
  );
}
