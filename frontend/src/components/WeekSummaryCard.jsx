import { CalendarDays, ChevronRight, Flame, ListChecks } from 'lucide-react';
import { Link } from 'react-router-dom';

const WEEKDAY_INITIALS = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S']; // getDay(): domingo = 0

function initial(iso) {
  const [y, m, d] = iso.split('-').map(Number);
  return WEEKDAY_INITIALS[new Date(y, m - 1, d).getDay()];
}

/** Resumo dos últimos 7 dias. `history` vem de GET /history?days=7. */
export default function WeekSummaryCard({ history, streak, error }) {
  const days = history?.completion_days ?? [];
  const activeDays = days.filter((d) => d.count > 0).length;
  const total = days.reduce((sum, d) => sum + d.count, 0);
  const max = Math.max(1, ...days.map((d) => d.count));

  return (
    <section className="card dash-card" aria-labelledby="week-title">
      <header className="dash-card__header">
        <h2 id="week-title">Resumo da semana</h2>
      </header>

      {error && <p className="error" role="alert">{error}</p>}
      {!history && !error && <p className="muted">Carregando...</p>}

      {history && (
        <>
          <ul className="week-stats">
            <li>
              <CalendarDays size={18} aria-hidden="true" />
              <span>{`${activeDays} de ${days.length} dias ativos`}</span>
            </li>
            <li>
              <ListChecks size={18} aria-hidden="true" />
              <span>{`${total} ${total === 1 ? 'tarefa concluída' : 'tarefas concluídas'}`}</span>
            </li>
            <li>
              <Flame size={18} aria-hidden="true" />
              <span>{`Sequência de ${streak} ${streak === 1 ? 'dia' : 'dias'}`}</span>
            </li>
          </ul>

          <div className="week-bars" aria-hidden="true">
            {days.map((d) => (
              <div key={d.date} className="week-bars__col" title={`${d.date.slice(8)}/${d.date.slice(5, 7)}: ${d.count}`}>
                <div className="week-bars__track">
                  <div
                    data-testid="week-bar"
                    className="week-bars__bar"
                    style={{ height: `${d.count ? Math.max(12, (d.count / max) * 100) : 0}%` }}
                  />
                </div>
                <span className="week-bars__label">{initial(d.date)}</span>
              </div>
            ))}
          </div>
        </>
      )}

      <Link to="/historico" className="btn btn--ghost dash-card__action">
        Ver histórico <ChevronRight size={18} aria-hidden="true" />
      </Link>
    </section>
  );
}
