import { ImagePlus, Trash2 } from 'lucide-react';
import { useId, useState } from 'react';
import { api, assetUrl } from '../api/client';

/** Envia uma imagem para o backend e devolve o caminho via onChange. */
export default function ImageUpload({
  value,
  onChange,
  label = 'Imagem (opcional)',
  endpoint = '/uploads/image',
  removable = true,
}) {
  const id = useId();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleFile(e) {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setError('A imagem deve ter no máximo 5 MB');
      return;
    }
    const form = new FormData();
    form.append('file', file);
    setBusy(true);
    setError('');
    try {
      const res = await api(endpoint, { method: 'POST', form });
      onChange(res.path ?? res.avatar_path, res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="field">
      <span>{label}</span>
      <div className="image-upload">
        {value && <img src={assetUrl(value)} alt="Prévia" className="image-upload__preview" />}
        <label htmlFor={id} className="btn btn--ghost">
          <ImagePlus size={18} aria-hidden="true" /> {busy ? 'Enviando...' : value ? 'Trocar' : 'Enviar imagem'}
        </label>
        <input id={id} type="file" accept="image/png,image/jpeg,image/webp" onChange={handleFile} hidden />
        {value && removable && (
          <button type="button" className="btn btn--danger" onClick={() => onChange(null)}>
            <Trash2 size={18} aria-hidden="true" /> Remover
          </button>
        )}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  );
}
