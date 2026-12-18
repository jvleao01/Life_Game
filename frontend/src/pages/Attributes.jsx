import Page from '../components/Page';
import { Archive, Pencil, Plus } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { api } from '../api/client';
import AttributeCard from '../components/AttributeCard';
import ColorPicker from '../components/ColorPicker';
import IconPicker from '../components/IconPicker';
import ImageUpload from '../components/ImageUpload';
import Modal from '../components/Modal';
import PartnerPanel from '../components/PartnerPanel';

const EMPTY = { name: '', color: '#0EA5E9', icon: 'Star', image_path: null }; // Azul-céu da paleta

function AttributeForm({ initial, onSave, onCancel }) {
  const [attr, setAttr] = useState(initial);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (patch) => setAttr((a) => ({ ...a, ...patch }));

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await onSave({ name: attr.name.trim(), color: attr.color, icon: attr.icon, image_path: attr.image_path });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <label className="field">
        <span>Nome</span>
        <input value={attr.name} onChange={(e) => set({ name: e.target.value })} required maxLength={50} />
      </label>
      <div className="field">
        <span>Cor</span>
        <ColorPicker value={attr.color} onChange={(color) => set({ color })} />
      </div>
      <div className="field">
        <span>Ícone</span>
        <IconPicker value={attr.icon} onChange={(icon) => set({ icon })} color={attr.color} />
      </div>
      <ImageUpload value={attr.image_path} onChange={(image_path) => set({ image_path })} />
      {error && <p className="error" role="alert">{error}</p>}
      <div className="form-actions">
        <button type="button" className="btn btn--ghost" onClick={onCancel}>Cancelar</button>
        <button type="submit" className="btn btn--primary" disabled={busy}>Salvar</button>
      </div>
    </form>
  );
}

export default function Attributes() {
  const [attributes, setAttributes] = useState(null);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    api('/attributes')
      .then(setAttributes)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);
  const close = useCallback(() => setEditing(null), []);

  async function save(body) {
    if (editing.mode === 'new') await api('/attributes', { method: 'POST', body });
    else await api(`/attributes/${editing.attr.id}`, { method: 'PATCH', body });
    setEditing(null);
    load();
  }

  async function archive(attr) {
    if (!window.confirm(`Arquivar o atributo "${attr.name}"? As tarefas dele deixam de aparecer.`)) return;
    try {
      await api(`/attributes/${attr.id}`, { method: 'PATCH', body: { archived: true } });
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  if (!attributes) return error ? <p className="error" role="alert">{error}</p> : <p className="muted">Carregando...</p>;

  return (
    <Page>
      <header className="page-header">
        <h1>Atributos</h1>
        <button className="btn btn--primary" onClick={() => setEditing({ mode: 'new', attr: EMPTY })}>
          <Plus size={18} aria-hidden="true" /> Novo atributo
        </button>
      </header>
      {error && <p className="error" role="alert">{error}</p>}
      <PartnerPanel onChange={load} />
      <div className="grid grid--2 grid--3">
        {attributes.map((attr) => (
          <div key={attr.id} className="attr-manage">
            <AttributeCard attribute={attr} />
            <div className="attr-manage__actions">
              <button className="btn btn--ghost btn--icon" aria-label={`Editar ${attr.name}`} onClick={() => setEditing({ mode: 'edit', attr })}>
                <Pencil size={18} />
              </button>
              {!attr.is_default && (
                <button className="btn btn--danger btn--icon" aria-label={`Arquivar ${attr.name}`} onClick={() => archive(attr)}>
                  <Archive size={18} />
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
      {editing && (
        <Modal title={editing.mode === 'new' ? 'Novo atributo' : 'Editar atributo'} onClose={close}>
          <AttributeForm initial={editing.attr} onSave={save} onCancel={close} />
        </Modal>
      )}
    </Page>
  );
}
