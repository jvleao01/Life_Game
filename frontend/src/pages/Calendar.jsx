import { Check, ChevronLeft, ChevronRight, Heart, Plus } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { api } from '../api/client';
import Modal from '../components/Modal';
import Page from '../components/Page';
import { WEEKDAYS } from '../lib/weekdays';

const MONTHS = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
];
const DATE_XP = 20;

const pad = (n) => String(n).padStart(2, '0');
const monthKey = (y, m) => `${y}-${pad(m + 1)}`; // m: 0-11
const capitalize = (text) => text.charAt(0).toUpperCase() + text.slice(1);

function todayIso() {
  const now = new Date();
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

/** Dia que fica selecionado ao abrir um mês: hoje, se for o mês atual, senão o dia 1. */
function defaultDay(year, month) {
  const today = todayIso();
  return today.startsWith(monthKey(year, month)) ? today : `${monthKey(year, month)}-01`;
}

function dayLabel(iso) {
  const [, m, d] = iso.split('-').map(Number);
  return `${d} de ${MONTHS[m - 1]}`;
}

function DateForm({ date, onSave, onCancel }) {
  const [form, setForm] = useState({ title: '', due_date: date, due_time: '', xp: DATE_XP });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (patch) => setForm((f) => ({ ...f, ...patch }));

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await onSave({ title: form.title.trim(), due_date: form.due_date, due_time: form.due_time || null, xp: Number(form.xp) });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <label className="field">
        <span>Título</span>
        <input value={form.title} onChange={(e) => set({ title: e.target.value })} required maxLength={120} />
      </label>
      <label className="field">
        <span>Data</span>
        <input type="date" value={form.due_date} onChange={(e) => set({ due_date: e.target.value })} required />
      </label>
      <label className="field">
        <span>Hora (opcional)</span>
        <input type="time" value={form.due_time} onChange={(e) => set({ due_time: e.target.value })} />
      </label>
      <label className="field">
        <span>XP</span>
        <input type="number" min={1} max={1000} value={form.xp} onChange={(e) => set({ xp: e.target.value })} required />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="form-actions">
        <button type="button" className="btn btn--ghost" onClick={onCancel}>Cancelar</button>
        <button type="submit" className="btn btn--primary" disabled={busy}>Salvar</button>
      </div>
    </form>
  );
}

export default function Calendar() {
  const now = new Date();
  const [view, setView] = useState({ year: now.getFullYear(), month: now.getMonth() });
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(todayIso);
  const [scheduling, setScheduling] = useState(false);
  const key = monthKey(view.year, view.month);

  const load = useCallback(() => {
    setError('');
    api(`/calendar?month=${key}`)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [key]);

  useEffect(load, [load]);
  const close = useCallback(() => setScheduling(false), []);

  function shift(delta) {
    const d = new Date(view.year, view.month + delta, 1);
    setView({ year: d.getFullYear(), month: d.getMonth() });
    setSelected(defaultDay(d.getFullYear(), d.getMonth()));
  }

  async function scheduleDate(form) {
    await api('/tasks', {
      method: 'POST',
      body: {
        title: form.title,
        attribute_id: data.couple_attribute_id,
        xp: form.xp,
        recurrence_type: 'once',
        weekdays: 0,
        due_date: form.due_date,
        due_time: form.due_time,
        mode: 'date',
      },
    });
    setScheduling(false);
    setSelected(form.due_date);
    // Encontro em outro mês: o calendário vai até ele (a troca de mês já recarrega).
    const [y, m] = form.due_date.split('-').map(Number);
    if (monthKey(y, m - 1) === key) load();
    else setView({ year: y, month: m - 1 });
  }

  const title = `${capitalize(MONTHS[view.month])} de ${view.year}`;
  const ready = data && data.month === key;
  // Segunda = 0 (mesma ordem de WEEKDAYS).
  const leading = (new Date(view.year, view.month, 1).getDay() + 6) % 7;
  const today = todayIso();
  const selectedDay = ready ? data.days.find((d) => d.date === selected) : null;

  return (
    <Page>
      <header className="page-header cal-header">
        <button type="button" className="btn btn--ghost btn--icon" aria-label="Mês anterior" onClick={() => shift(-1)}>
          <ChevronLeft size={20} />
        </button>
        <h1>{title}</h1>
        <button type="button" className="btn btn--ghost btn--icon" aria-label="Próximo mês" onClick={() => shift(1)}>
          <ChevronRight size={20} />
        </button>
      </header>

      {error && <p className="error" role="alert">{error}</p>}

      {!ready ? (
        !error && <p className="muted">Carregando...</p>
      ) : (
        <>
          <div className="cal-grid" role="group" aria-label={title}>
            {WEEKDAYS.map((w) => (
              <span key={w} className="cal-weekday muted" aria-hidden="true">{w}</span>
            ))}
            {Array.from({ length: leading }, (_, i) => <span key={`blank-${i}`} aria-hidden="true" />)}
            {data.days.map((day) => {
              const dates = day.tasks.filter((t) => t.mode === 'date');
              const others = day.tasks.length - dates.length;
              const n = day.tasks.length;
              const classes = ['cal-day'];
              if (day.date === today) classes.push('cal-day--today');
              if (day.date === selected) classes.push('cal-day--selected');
              return (
                <button
                  key={day.date}
                  type="button"
                  className={classes.join(' ')}
                  aria-label={`${dayLabel(day.date)}, ${n} ${n === 1 ? 'tarefa' : 'tarefas'}`}
                  aria-pressed={day.date === selected}
                  onClick={() => setSelected(day.date)}
                >
                  <span className="cal-day__number">{Number(day.date.slice(8))}</span>
                  {others > 0 && <span className="cal-day__count">{others}</span>}
                  {dates.map((t) => (
                    <span key={t.id} className="cal-day__date">{t.title}</span>
                  ))}
                </button>
              );
            })}
          </div>

          {selectedDay && (
            <section className="card cal-detail" aria-label={`Tarefas de ${dayLabel(selectedDay.date)}`}>
              <header className="cal-detail__header">
                <h2>{capitalize(dayLabel(selectedDay.date))}</h2>
                {data.has_partner && (
                  <button type="button" className="btn btn--primary" onClick={() => setScheduling(true)}>
                    <Plus size={18} aria-hidden="true" /> Marcar encontro
                  </button>
                )}
              </header>
              {selectedDay.tasks.length === 0 ? (
                <p className="muted">Nada marcado para este dia.</p>
              ) : (
                <ul className="cal-detail__list">
                  {selectedDay.tasks.map((t) => (
                    <li key={t.id} className={`cal-task${t.completed ? ' cal-task--done' : ''}`} style={{ '--attr': t.color }}>
                      {t.mode === 'date' ? <Heart size={16} aria-hidden="true" /> : <span className="cal-task__dot" aria-hidden="true" />}
                      <span className="cal-task__title">{t.title}</span>
                      {t.due_time && <span className="muted">{`às ${t.due_time}`}</span>}
                      {t.completed && <Check size={16} aria-label="Feita" />}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
        </>
      )}

      {scheduling && (
        <Modal title="Marcar encontro" onClose={close}>
          <DateForm date={selected} onSave={scheduleDate} onCancel={close} />
        </Modal>
      )}
    </Page>
  );
}
