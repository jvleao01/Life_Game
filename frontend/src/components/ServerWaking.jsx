import { Loader } from 'lucide-react';
import { useEffect, useState } from 'react';

/** Aviso quando o servidor demora: na hospedagem gratuita ele dorme após 15 min sem uso. */
export default function ServerWaking() {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const onSlow = (e) => setSlow(e.detail);
    window.addEventListener('lg:slow', onSlow);
    return () => window.removeEventListener('lg:slow', onSlow);
  }, []);
  if (!slow) return null;
  return (
    <div className="waking" role="status">
      <Loader size={20} className="waking__icon" aria-hidden="true" />
      <span>Acordando o servidor. Depois de um tempo sem uso, isso leva cerca de 1 minuto.</span>
    </div>
  );
}
