import { HeartHandshake } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { api } from '../api/client';

/** Convite e parceria do atributo Relacionamento (fica no topo de Atributos). */
export default function PartnerPanel({ onChange }) {
  const [state, setState] = useState(null);
  const [username, setUsername] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api('/partner')
      .then(setState)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  async function run(action) {
    setBusy(true);
    setError('');
    try {
      await action();
      setUsername('');
      onChange?.();
      load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  if (!state) return error ? <p className="error" role="alert">{error}</p> : null;

  let body;
  if (state.partner) {
    body = (
      <div className="partner-panel__row">
        <p>{`Compartilhando o Relacionamento com ${state.partner.display_name}`}</p>
        <button
          type="button"
          className="btn btn--danger"
          disabled={busy}
          onClick={() => {
            if (!window.confirm('Encerrar a parceria? Cada um fica com uma cópia do atributo.')) return;
            run(() => api('/partner', { method: 'DELETE' }));
          }}
        >
          Encerrar parceria
        </button>
      </div>
    );
  } else if (state.outgoing) {
    body = (
      <div className="partner-panel__row">
        <p>{`Convite enviado para ${state.outgoing.to_name}`}</p>
        <button
          type="button"
          className="btn btn--ghost"
          disabled={busy}
          onClick={() => run(() => api(`/partner/invites/${state.outgoing.id}/cancel`, { method: 'POST' }))}
        >
          Cancelar convite
        </button>
      </div>
    );
  } else {
    body = (
      <form
        className="partner-panel__row"
        onSubmit={(e) => {
          e.preventDefault();
          run(() => api('/partner/invite', { method: 'POST', body: { username: username.trim() } }));
        }}
      >
        <label className="field partner-panel__field">
          <span>Nome de usuário do parceiro(a)</span>
          <input value={username} onChange={(e) => setUsername(e.target.value)} required maxLength={50} autoCapitalize="none" />
        </label>
        <button type="submit" className="btn btn--primary" disabled={busy}>Convidar</button>
      </form>
    );
  }

  return (
    <section className="card partner-panel" aria-label="Parceria">
      <h2 className="partner-panel__title">
        <HeartHandshake size={20} aria-hidden="true" /> Relacionamento a dois
      </h2>
      {body}
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  );
}
