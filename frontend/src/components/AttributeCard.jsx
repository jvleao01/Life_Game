import EntityIcon from './EntityIcon';
import ProgressBar from './ProgressBar';

export default function AttributeCard({ attribute }) {
  const { name, color, icon, image_path, level, xp_into_level, xp_needed, partner_name } = attribute;
  return (
    <article className="card attr-card" style={{ '--attr': color }}>
      <div className="attr-card__top">
        <EntityIcon icon={icon} image={image_path} color={color} label={name} />
        <div className="attr-card__info">
          <h3>{name}</h3>
          <span className="attr-card__xp muted">{`${xp_into_level} / ${xp_needed} XP`}</span>
          {partner_name && <span className="attr-card__partner muted">{`com ${partner_name}`}</span>}
        </div>
        <span className="attr-card__level display" style={{ color }}>{`Nv. ${level}`}</span>
      </div>
      <ProgressBar value={xp_into_level} max={xp_needed} color={color} label={`Progresso de ${name}`} />
    </article>
  );
}
