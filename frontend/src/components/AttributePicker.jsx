import EntityIcon from './EntityIcon';

/** Escolha do atributo pelos ícones (grupo de opções), em vez de uma lista suspensa. */
export default function AttributePicker({ attributes, value, onChange }) {
  return (
    <div className="attr-picker" role="radiogroup" aria-label="Atributo">
      {attributes.map((attr) => {
        const selected = attr.id === value;
        return (
          <button
            key={attr.id}
            type="button"
            role="radio"
            aria-checked={selected}
            aria-label={attr.name}
            title={attr.name}
            className="attr-picker__option"
            style={selected ? { borderColor: attr.color, background: `${attr.color}1f` } : undefined}
            onClick={() => onChange(attr.id)}
          >
            <EntityIcon icon={attr.icon} image={attr.image_path} color={attr.color} label={attr.name} size={40} />
            <span className="attr-picker__name" aria-hidden="true">{attr.name}</span>
          </button>
        );
      })}
    </div>
  );
}
