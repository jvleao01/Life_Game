import { useEffect } from 'react';

export default function XpToast({ amount, color, onDone }) {
  useEffect(() => {
    const id = setTimeout(() => onDone?.(), 1200);
    return () => clearTimeout(id);
  }, [onDone]);
  return (
    <span className="xp-toast display" style={{ color }} role="status">
      {`+${amount} XP`}
    </span>
  );
}
