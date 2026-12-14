import { assetUrl } from '../api/client';
import { getIcon } from '../lib/icons';

/** Ícone de atributo/tarefa: usa a imagem enviada se houver, senão o ícone lucide. */
export default function EntityIcon({ icon, image, color, label, size = 44 }) {
  if (image) {
    return (
      <img
        className="entity-icon entity-icon--image"
        src={assetUrl(image)}
        alt={label}
        width={size}
        height={size}
        style={{ borderColor: color }}
      />
    );
  }
  const Icon = getIcon(icon);
  return (
    <span
      className="entity-icon"
      style={{ width: size, height: size, color, background: `${color}22`, borderColor: `${color}55` }}
      aria-hidden="true"
    >
      <Icon size={Math.round(size * 0.5)} />
    </span>
  );
}
