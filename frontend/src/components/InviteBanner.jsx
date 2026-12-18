import { useEffect, useState } from 'react';
import { api } from '../api/client';

/** Convites de parceria recebidos (topo do Painel). */
export default function InviteBanner({ onAccepted }) {
  const [invites, setInvites] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    api('/partner')
      .then((s) => setInvites(s?.incoming ?? []))
      .catch(() => {}); // o Painel funciona sem isso
  }, []);

  async function answer(invite, action) {
    setBusy(invite.id);
    setError('');
    try {
      await api(`/partner/invites/${invite.id}/${action}`, { method: 'POST' });
      setInvites(action === 'accept' ? [] : (list) => list.filter((i) => i.id !== invite.id));
      if (action === 'accept') onAccepted?.();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(null);
    }
  }

  if (invites.length === 0) return null;
  return (
    <div className="invite-banner">
      {invites.map((invite) => (
        <div key={invite.id} className="card invite-banner__item">
          <p>{`${invite.from_name} quer compartilhar o Relacionamento`}</p>
          <div className="invite-banner__actions">
            <button type="button" className="btn btn--ghost" disabled={busy === invite.id} onClick={() => answer(invite, 'decline')}>
              Recusar
            </button>
            <button type="button" className="btn btn--primary" disabled={busy === invite.id} onClick={() => answer(invite, 'accept')}>
              Aceitar
            </button>
          </div>
        </div>
      ))}
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  );
}
