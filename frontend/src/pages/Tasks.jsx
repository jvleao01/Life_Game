import Page from '../components/Page';
import { Archive, Pencil, Plus } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { api } from '../api/client';
import AttributePicker from '../components/AttributePicker';
import EntityIcon from '../components/EntityIcon';
import IconPicker from '../components/IconPicker';
import ImageUpload from '../components/ImageUpload';
import Modal from '../components/Modal';
import { describeRecurrence, WEEKDAYS } from '../lib/weekdays';

const XP_SUGGESTIONS = [5, 10, 20, 40];
// Tipos de tarefa no atributo do casal.
const MODES = [
  ['self', 'Eu'],
  ['partner', 'Parceiro(a)'],
  ['together', 'Juntos'],
  ['date', 'Encontro'],
];
const MODE_TAGS = { partner: 'Para parceiro(a)', together: 'Juntos', date: 'Encontro' };
const DATE_XP = 20;

const RECURRENCES = [
  ['daily', 'Todo dia'],
  ['weekdays', 'Dias da semana'],
  ['once', 'Uma vez'],
];

function emptyTask(attributeId) {
  return {
    title: '',
    attribute_id: attributeId,
    xp: 10,
    recurrence_type: 'daily',
    weekdays: 0,
    due_date: null,
    icon: null,
    image_path: null,
    mode: 'self',
    due_time: null,
  };
}

function TaskForm({ initial, attributes, onSave, onCancel }) {
  const [task, setTask] = useState(initial);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (patch) => setTask((t) => ({ ...t, ...patch }));
  const current = attributes.find((a) => a.id === task.attribute_id);
  const color = current?.color;
  const shared = Boolean(current?.shared);
  const mode = shared ? (task.mode ?? 'self') : 'self';
  const isDate = mode === 'date';

  function pickAttribute(attribute_id) {
    const next = attributes.find((a) => a.id === attribute_id);
    set(next?.shared ? { attribute_id } : { attribute_id, mode: 'self', due_time: null });
  }

  function pickMode(value) {
    if (value === 'date') {
      // Encontro é sempre numa data; o XP sugerido sobe se ainda estiver no padrão.
      set({ mode: value, recurrence_type: 'once', xp: Number(task.xp) === 10 ? DATE_XP : task.xp });
    } else {
      set({ mode: value });
    }
  }

  async function submit(e) {
    e.preventDefault();
    if (task.recurrence_type === 'weekdays' && task.weekdays === 0) {
      setError('Escolha pelo menos um dia');
      return;
    }
    if (task.recurrence_type === 'once' && !task.due_date) {
      setError('Informe a data');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const body = {
        title: task.title.trim(),
        attribute_id: task.attribute_id,
        xp: Number(task.xp),
        recurrence_type: task.recurrence_type,
        weekdays: task.recurrence_type === 'weekdays' ? task.weekdays : 0,
        due_date: task.recurrence_type === 'once' ? task.due_date : null,
        icon: task.icon,
        image_path: task.image_path,
        mode,
        due_time: isDate && task.due_time ? task.due_time : null,
      };
      await onSave(body);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <label className="field">
        <span>Título</span>
        <input value={task.title} onChange={(e) => set({ title: e.target.value })} required maxLength={120} />
      </label>

      <div className="field">
        <span>Atributo</span>
        <AttributePicker attributes={attributes} value={task.attribute_id} onChange={pickAttribute} />
      </div>

      {shared && (
        <div className="field" role="group" aria-labelledby="task-mode-label">
          <span id="task-mode-label">Para quem</span>
          <div className="chip-row">
            {MODES.map(([value, label]) => (
              <button key={value} type="button" className="chip" aria-pressed={mode === value} onClick={() => pickMode(value)}>
                {label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="field">
        <label htmlFor="task-xp">XP</label>
        <div className="xp-row">
          <input
            id="task-xp"
            type="number"
            min={1}
            max={1000}
            value={task.xp}
            onChange={(e) => set({ xp: e.target.value })}
            required
          />
          <div className="chip-row">
            {XP_SUGGESTIONS.map((xp) => (
              <button
                key={xp}
                type="button"
                className="chip"
                aria-pressed={Number(task.xp) === xp}
                onClick={() => set({ xp })}
              >
                {`${xp} XP`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {!isDate && (
        <div className="field">
          <span>Recorrência</span>
          <div className="chip-row">
            {RECURRENCES.map(([value, label]) => (
              <button
                key={value}
                type="button"
                className="chip"
                aria-pressed={task.recurrence_type === value}
                onClick={() => set({ recurrence_type: value })}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      )}

      {!isDate && task.recurrence_type === 'weekdays' && (
        <div className="field">
          <span>Dias</span>
          <div className="chip-row">
            {WEEKDAYS.map((label, i) => {
              const bit = 1 << i;
              return (
                <button
                  key={label}
                  type="button"
                  className="chip"
                  aria-pressed={Boolean(task.weekdays & bit)}
                  onClick={() => set({ weekdays: task.weekdays ^ bit })}
                >
                  {label}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {task.recurrence_type === 'once' && (
        <label className="field">
          <span>Data</span>
          <input type="date" value={task.due_date ?? ''} onChange={(e) => set({ due_date: e.target.value || null })} />
        </label>
      )}

      {isDate && (
        <label className="field">
          <span>Hora (opcional)</span>
          <input type="time" value={task.due_time ?? ''} onChange={(e) => set({ due_time: e.target.value || null })} />
        </label>
      )}

      <div className="field">
        <span>Ícone (opcional, usa o do atributo se vazio)</span>
        <IconPicker value={task.icon} onChange={(icon) => set({ icon: icon === task.icon ? null : icon })} color={color} />
      </div>

      <ImageUpload value={task.image_path} onChange={(image_path) => set({ image_path })} />

      {error && <p className="error" role="alert">{error}</p>}

      <div className="form-actions">
        <button type="button" className="btn btn--ghost" onClick={onCancel}>Cancelar</button>
        <button type="submit" className="btn btn--primary" disabled={busy}>Salvar</button>
      </div>
    </form>
  );
}

export default function Tasks() {
  const [tasks, setTasks] = useState([]);
  const [attributes, setAttributes] = useState([]);
  const [editing, setEditing] = useState(null); // null | {mode:'new'|'edit', task}
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);

  const load = useCallback(async () => {
    try {
      const [attrs, list] = await Promise.all([api('/attributes'), api('/tasks')]);
      setAttributes(attrs);
      setTasks(list);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoaded(true);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const close = useCallback(() => setEditing(null), []);

  async function save(body) {
    if (editing.mode === 'new') await api('/tasks', { method: 'POST', body });
    else await api(`/tasks/${editing.task.id}`, { method: 'PATCH', body });
    setEditing(null);
    load();
  }

  async function archive(task) {
    if (!window.confirm(`Arquivar a tarefa "${task.title}"?`)) return;
    try {
      await api(`/tasks/${task.id}`, { method: 'DELETE' });
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  if (!loaded) return <p className="muted">Carregando...</p>;

  return (
    <Page>
      <header className="page-header">
        <h1>Tarefas</h1>
        <button
          className="btn btn--primary"
          onClick={() => setEditing({ mode: 'new', task: emptyTask(attributes[0]?.id) })}
          disabled={attributes.length === 0}
        >
          <Plus size={18} aria-hidden="true" /> Nova tarefa
        </button>
      </header>

      {error && <p className="error" role="alert">{error}</p>}
      {tasks.length === 0 && <p className="muted">Nenhuma tarefa ainda. Crie a primeira para começar a ganhar XP.</p>}

      {attributes.map((attr) => {
        const group = tasks.filter((t) => t.attribute_id === attr.id);
        if (group.length === 0) return null;
        const headingId = `group-${attr.id}`;
        return (
          <section key={attr.id} className="task-group" aria-labelledby={headingId}>
            <h2 id={headingId} className="task-group__title" style={{ color: attr.color }}>{attr.name}</h2>
            <ul className="task-list">
              {group.map((task) => (
                <li key={task.id} className="card task-row" style={{ borderLeftColor: attr.color }}>
                  <EntityIcon
                    icon={task.icon ?? attr.icon}
                    image={task.image_path}
                    color={attr.color}
                    label={task.title}
                    size={40}
                  />
                  <div className="task-row__text">
                    <span className="task-row__title">
                      {task.title}
                      {MODE_TAGS[task.mode] && <span className="tag">{MODE_TAGS[task.mode]}</span>}
                    </span>
                    <span className="muted task-row__meta">{`${describeRecurrence(task)} · ${task.xp} XP`}</span>
                  </div>
                  <button
                    className="btn btn--ghost btn--icon"
                    aria-label={`Editar ${task.title}`}
                    onClick={() => setEditing({ mode: 'edit', task })}
                  >
                    <Pencil size={18} />
                  </button>
                  <button className="btn btn--danger btn--icon" aria-label={`Arquivar ${task.title}`} onClick={() => archive(task)}>
                    <Archive size={18} />
                  </button>
                </li>
              ))}
            </ul>
          </section>
        );
      })}

      {editing && (
        <Modal title={editing.mode === 'new' ? 'Nova tarefa' : 'Editar tarefa'} onClose={close}>
          <TaskForm initial={editing.task} attributes={attributes} onSave={save} onCancel={close} />
        </Modal>
      )}
    </Page>
  );
}
