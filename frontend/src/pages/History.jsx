import Page from '../components/Page';
import { useEffect, useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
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
  const chartData = data?.series.map((p) => ({ date: shortDate(p.date), ...p.attributes })) ?? [];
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

          <div className="card" style={{ marginTop: '1rem' }}>
            <h2 style={{ marginBottom: '0.75rem' }}>Evolução de XP</h2>
            <div className="chart">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 8, right: 12, bottom: 0, left: -12 }}>
                  <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
                  <XAxis dataKey="date" stroke="var(--muted)" fontSize={12} minTickGap={16} />
                  <YAxis stroke="var(--muted)" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 10 }}
                    labelStyle={{ color: 'var(--text)' }}
                  />
                  <Legend />
                  {attributes.map((a) => (
                    <Line
                      key={a.id}
                      type="monotone"
                      dataKey={String(a.id)}
                      name={a.name}
                      stroke={a.color}
                      strokeWidth={2}
                      dot={false}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </Page>
  );
}
