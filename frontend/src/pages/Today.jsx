import Page from '../components/Page';
import { Check, Flame } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import EntityIcon from '../components/EntityIcon';
import XpToast from '../components/XpToast';

function formatDate(iso) {
  const [y, m, d] = iso.split('-').map(Number);
  const text = new Date(y, m - 1, d).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' });
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Linha extra das tarefas do casal (quem pediu, quem falta, horário). */
function coupleNote(task, partnerName) {
  const partner = partnerName ?? 'parceiro(a)';
  if (task.mode === 'partner' && task.requested_by) return `pedida por ${task.requested_by}`;
  if (task.mode === 'together' && !task.completed) {
    if (task.my_mark) return `aguardando ${partner}`;
    if (task.partner_mark) return `${partner} já fez`;
  }
  if (task.mode === 'date' && task.due_time) return `às ${task.due_time}`;
  return null;
}

/** Na "Juntos" a caixa mostra a minha parte; nas outras, a conclusão. */
function isChecked(task) {
  return task.mode === 'together' ? Boolean(task.my_mark) || task.completed : task.completed;
}

export default function Today() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(null);
  const [toasts, setToasts] = useState({});

  const load = useCallback(() => {
    api('/today')
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  const dropToast = useCallback((id) => {
    setToasts((t) => {
      const next = { ...t };
      delete next[id];
      return next;
    });
  }, []);

  async function toggle(task) {
    setBusy(task.id);
    setError('');
    try {
      if (isChecked(task)) {
        await api(`/today/${task.id}/complete`, { method: 'DELETE' });
        setData((d) => ({
          ...d,
          tasks: d.tasks.map((t) => (t.id === task.id ? { ...t, completed: false, xp_awarded: null, my_mark: false } : t)),
        }));
      } else {
        const res = await api(`/today/${task.id}/complete`, { method: 'POST' });
        const mark = task.mode === 'together' ? { my_mark: true } : {};
        if (res.waiting) {
          setData((d) => ({ ...d, tasks: d.tasks.map((t) => (t.id === task.id ? { ...t, ...mark } : t)) }));
        } else {
          setData((d) => ({
            ...d,
            tasks: d.tasks.map((t) => (t.id === task.id ? { ...t, ...mark, completed: true, xp_awarded: res.xp_awarded } : t)),
          }));
          setToasts((t) => ({ ...t, [task.id]: res.xp_awarded }));
        }
      }
      // Atualiza streak/bônus sem bloquear a interface.
      api('/today')
        .then((fresh) => fresh && setData((d) => ({ ...d, streak: fresh.streak, multiplier: fresh.multiplier })))
        .catch(() => {});
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(null);
    }
  }

  if (!data) return error ? <p className="error" role="alert">{error}</p> : <p className="muted">Carregando...</p>;

  const done = data.tasks.filter((t) => t.completed).length;
  const bonus = Math.round((data.multiplier - 1) * 100);

  return (
    <Page>
      <header className="page-header">
        <div>
          <h1>Missões do dia</h1>
          <p className="muted" style={{ margin: 0 }}>{formatDate(data.date)}</p>
        </div>
        <div className="today__stats">
          <span className="pill">
            <Flame size={16} aria-hidden="true" /> {`${data.streak} ${data.streak === 1 ? 'dia' : 'dias'}`}
          </span>
          <span className="pill pill--primary">{`Bônus +${bonus}%`}</span>
        </div>
      </header>

      {error && <p className="error" role="alert">{error}</p>}

      {data.tasks.length === 0 ? (
        <div className="card empty">
          <p>Nenhuma missão para hoje</p>
          <Link className="btn btn--primary" to="/tarefas">Criar tarefa</Link>
        </div>
      ) : (
        <>
          <p className="muted">{`${done} de ${data.tasks.length} concluídas`}</p>
          <ul className="mission-list">
            {data.tasks.map((task) => {
              const color = task.attribute.color;
              const note = coupleNote(task, data.partner_name);
              return (
                <li key={task.id} className={`card mission${task.completed ? ' mission--done' : ''}`} style={{ '--attr': color }}>
                  <label className="mission__label">
                    <input
                      type="checkbox"
                      className="mission__input"
                      checked={isChecked(task)}
                      disabled={busy === task.id}
                      onChange={() => toggle(task)}
                      aria-label={task.title}
                    />
                    <span className="mission__check" aria-hidden="true">
                      {isChecked(task) && <Check size={20} />}
                    </span>
                    <EntityIcon
                      icon={task.icon ?? task.attribute.icon}
                      image={task.image_path ?? task.attribute.image_path}
                      color={color}
                      label={task.title}
                      size={40}
                    />
                    <span className="mission__text">
                      <span className="mission__title">{task.title}</span>
                      <span className="muted mission__meta">
                        {task.attribute.name} · {task.completed ? `+${task.xp_awarded} XP` : `${task.xp} XP`}
                        {note && ` · ${note}`}
                      </span>
                    </span>
                  </label>
                  {toasts[task.id] && (
                    <XpToast amount={toasts[task.id]} color={color} onDone={() => dropToast(task.id)} />
                  )}
                </li>
              );
            })}
          </ul>
        </>
      )}
    </Page>
  );
}
