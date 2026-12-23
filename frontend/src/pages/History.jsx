import Page from '../components/Page';
import ActivityRibbon from '../components/ActivityRibbon/ActivityRibbon';
import { useEffect, useMemo, useState } from 'react';
import { api } from '../api/client';

const RANGES = [7, 30, 90];

function shortDate(iso) {
  const [, m, d] = iso.split('-');
  return `${d}/${m}`;
}

function cellTitle({ date, count }) {
  return `${shortDate(date)}: ${count} ${count === 1 ? 'tarefa' : 'tarefas'}`;
}

function intensity(count, max) {
  if (count === 0) return 0;
  return 0.25 + 0.75 * (count / Math.max(max, 1));
}

export default function History() {
  const [days, setDays] = useState(7);
  const [data, setData] = useState(null);
  const [attributes, setAttributes] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    api('/attributes')
      .then(setAttributes)
      .catch(() => {});
  }, []);

  useEffect(() => {
    setError('');
    api(`/history?days=${days}`)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [days]);

  const maxCount = data ? Math.max(...data.completion_days.map((d) => d.count), 0) : 0;
  const chart = useMemo(() => {
    const points = data?.series ?? [];
    const series = attributes
      .filter((a) => points.some((p) => a.id in p.attributes))
      .map((a) => ({ id: a.id, name: a.name, color: a.color, values: points.map((p) => p.attributes[a.id] ?? 0) }));
    const totals = points.map((p, i) => ({
      label: shortDate(p.date),
      value: series.reduce((sum, s) => sum + s.values[i], 0),
    }));
    return { series, totals };
  }, [data, attributes]);
  const activeDays = data?.completion_days.filter((d) => d.count > 0).length ?? 0;

  return (
    <Page>
      <header className="page-header">
        <h1>Histórico</h1>
        <div className="chip-row" role="group" aria-label="Período">
          {RANGES.map((r) => (
            <button key={r} type="button" className="chip" aria-pressed={days === r} onClick={() => setDays(r)}>
              {`${r} dias`}
            </button>
          ))}
        </div>
      </header>

      {error && <p className="error" role="alert">{error}</p>}
      {!data && !error && <p className="muted">Carregando...</p>}

      {data && (
        <>
          <div className="card">
            <div className="page-header" style={{ marginBottom: '0.75rem' }}>
              <h2>Dias cumpridos</h2>
              <span className="muted">{`${activeDays} de ${days} dias com missões`}</span>
            </div>
            <div className={`heatmap heatmap--${days}`}>
              {data.completion_days.map((d) => (
                <span
                  key={d.date}
                  data-testid="day-cell"
                  className="heatmap__cell"
                  title={cellTitle(d)}
                  aria-label={cellTitle(d)}
                  style={{ '--level': intensity(d.count, maxCount) }}
                >
                  {days === 7 && <span className="heatmap__label">{shortDate(d.date)}</span>}
                </span>
              ))}
            </div>
          </div>

          {chart.series.length > 0 && (
            <ActivityRibbon
              className="history-ribbon"
              label="Evolução de XP"
              unit="XP"
              data={chart.totals}
              series={chart.series}
              color="var(--muted)"
              width="100%"
              height={220}
            />
          )}
        </>
      )}
    </Page>
  );
}
