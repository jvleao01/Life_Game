import Page from '../components/Page';
import { ChevronRight, Flame, User } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, assetUrl } from '../api/client';
import CircularCarousel from '../components/CircularCarousel/CircularCarousel';
import InviteBanner from '../components/InviteBanner';
import PendingTasksCard from '../components/PendingTasksCard';
import WeekSummaryCard from '../components/WeekSummaryCard';
import { useTheme } from '../context/ThemeContext';
import { attributeCardSrc, attributeSubtitle } from '../lib/attributeCard';

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const { theme } = useTheme();

  const carouselItems = useMemo(
    () =>
      (data?.attributes ?? []).map((a) => ({
        src: attributeCardSrc(a, theme),
        alt: `${a.name}, ${attributeSubtitle(a)}`,
        title: a.name,
        subtitle: attributeSubtitle(a),
      })),
    [data, theme],
  );

  const [today, setToday] = useState({ data: null, error: '' });
  const [history, setHistory] = useState({ data: null, error: '' });

  const loadDashboard = useCallback(() => {
    api('/dashboard')
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    loadDashboard();
    // Os cards carregam de forma independente: um erro não derruba o Painel.
    api('/today')
      .then((d) => setToday({ data: d, error: '' }))
      .catch((e) => setToday({ data: null, error: e.message }));
    api('/history?days=7')
      .then((d) => setHistory({ data: d, error: '' }))
      .catch((e) => setHistory({ data: null, error: e.message }));
  }, [loadDashboard]);

  if (!data) return error ? <p className="error" role="alert">{error}</p> : <p className="muted">Carregando...</p>;

  const { user, overall_level, total_xp, streak } = data;
  return (
    <Page>
      <InviteBanner onAccepted={loadDashboard} />
      <div className="card hero">
        {user.avatar_path ? (
          <img className="hero__avatar" src={assetUrl(user.avatar_path)} alt={user.display_name} />
        ) : (
          <span className="hero__avatar hero__avatar--icon" aria-hidden="true">
            <User size={40} />
          </span>
        )}
        <div className="hero__info">
          <p className="muted hero__label">Personagem</p>
          <h1>{user.display_name}</h1>
          <div className="hero__stats">
            <span className="pill pill--primary display">{`Nível ${overall_level}`}</span>
            <span className="pill">{`${total_xp} XP total`}</span>
            <span className="pill">
              <Flame size={16} aria-hidden="true" /> {`${streak} ${streak === 1 ? 'dia' : 'dias'}`}
            </span>
          </div>
        </div>
      </div>

      <header className="page-header" style={{ marginTop: '1.5rem' }}>
        <h2>Atributos</h2>
        <Link to="/atributos" className="btn btn--ghost">
          Gerenciar atributos <ChevronRight size={18} aria-hidden="true" />
        </Link>
      </header>
      <div className="attr-carousel">
        <CircularCarousel
          items={carouselItems}
          ariaLabel="Atributos do personagem"
          preset="cylinder"
          intro="rise"
          cardWidth={220}
          aspectRatio={0.8}
          speed={14}
          fadeColor={theme === 'light' ? '#f4f4f5' : '#0a0a0a'}
          cornerRadius={14}
          captions
        />
      </div>

      <div className="dash-row">
        <PendingTasksCard today={today.data} error={today.error} />
        <WeekSummaryCard history={history.data} streak={streak} error={history.error} />
      </div>
    </Page>
  );
}
