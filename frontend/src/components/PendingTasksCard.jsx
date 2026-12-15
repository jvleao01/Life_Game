import { CheckCheck, ChevronRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import EntityIcon from './EntityIcon';

/** Card do Painel com as missões de hoje que ainda faltam. `today` vem de GET /today. */
export default function PendingTasksCard({ today, error }) {
  const pending = today?.tasks.filter((t) => !t.completed) ?? [];
  const done = today ? today.tasks.length - pending.length : 0;

  return (
    <section className="card dash-card" aria-labelledby="pending-title">
      <header className="dash-card__header">
        <h2 id="pending-title">Missões pendentes</h2>
        {today && today.tasks.length > 0 && (
          <span className="muted dash-card__meta">{`${done} de ${today.tasks.length} concluídas`}</span>
        )}
      </header>

      {error && <p className="error" role="alert">{error}</p>}
      {!today && !error && <p className="muted">Carregando...</p>}

      {today && today.tasks.length === 0 && <p className="muted">Nenhuma missão para hoje.</p>}

      {today && today.tasks.length > 0 && pending.length === 0 && (
        <p className="dash-card__done">
          <CheckCheck size={20} aria-hidden="true" /> Todas as missões de hoje concluídas
        </p>
      )}

      {pending.length > 0 && (
        <ul className="pending-list">
          {pending.map((task) => (
            <li key={task.id} className="pending-list__item" style={{ '--attr': task.attribute.color }}>
              <EntityIcon
                icon={task.icon ?? task.attribute.icon}
                image={task.image_path ?? task.attribute.image_path}
                color={task.attribute.color}
                label={task.title}
                size={34}
              />
              <span className="pending-list__text">
                <span className="pending-list__title">{task.title}</span>
                <span className="muted pending-list__meta">{`${task.attribute.name} · ${task.xp} XP`}</span>
              </span>
            </li>
          ))}
        </ul>
      )}

      <Link to="/hoje" className="btn btn--primary dash-card__action">
        Ir para Hoje <ChevronRight size={18} aria-hidden="true" />
      </Link>
    </section>
  );
}
