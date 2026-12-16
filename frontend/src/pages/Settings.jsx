import Page from '../components/Page';
import { LogOut, Moon, Sun } from 'lucide-react';
import { useState } from 'react';
import { api } from '../api/client';
import ImageUpload from '../components/ImageUpload';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const TIMEZONE_LABELS = {
  'America/Sao_Paulo': 'São Paulo',
  'America/Belem': 'Belém',
  'America/Cuiaba': 'Cuiabá',
  'America/Noronha': 'Fernando de Noronha',
};

const TIMEZONES = [
  'America/Sao_Paulo',
  'America/Manaus',
  'America/Belem',
  'America/Fortaleza',
  'America/Recife',
  'America/Cuiaba',
  'America/Porto_Velho',
  'America/Rio_Branco',
  'America/Noronha',
];

export default function Settings() {
  const { user, setUser, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [name, setName] = useState(user?.display_name ?? '');
  const [timezone, setTimezone] = useState(user?.timezone ?? 'America/Sao_Paulo');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  async function saveProfile(e) {
    e.preventDefault();
    setMessage('');
    setError('');
    try {
      setUser(await api('/me', { method: 'PATCH', body: { display_name: name.trim(), timezone: timezone.trim() } }));
      setMessage('Perfil salvo');
    } catch (err) {
      setError(err.message);
    }
  }

  const tzOptions = TIMEZONES.includes(timezone) ? TIMEZONES : [timezone, ...TIMEZONES];

  return (
    <Page className="settings">
      <header className="page-header">
        <h1>Ajustes</h1>
      </header>

      <form className="card" onSubmit={saveProfile}>
        <h2 style={{ marginBottom: '1rem' }}>Perfil</h2>
        <ImageUpload
          label="Avatar"
          endpoint="/me/avatar"
          value={user?.avatar_path}
          removable={false}
          onChange={(_path, res) => res && setUser(res)}
        />
        <label className="field">
          <span>Nome de exibição</span>
          <input value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} />
        </label>
        <label className="field">
          <span>Fuso horário (define quando o dia vira)</span>
          <select value={timezone} onChange={(e) => setTimezone(e.target.value)}>
            {tzOptions.map((tz) => (
              <option key={tz} value={tz}>{TIMEZONE_LABELS[tz] ?? tz.replace('America/', '').replace('_', ' ')}</option>
            ))}
          </select>
        </label>
        {message && <p className="muted" role="status">{message}</p>}
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn btn--primary" type="submit">Salvar perfil</button>
      </form>

      <div className="card" style={{ marginTop: '1rem' }}>
        <h2 style={{ marginBottom: '1rem' }}>Aparência</h2>
        <button className="btn btn--ghost" type="button" onClick={toggleTheme}>
          {theme === 'dark' ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
          {theme === 'dark' ? 'Usar tema claro' : 'Usar tema escuro'}
        </button>
      </div>

      <div className="card" style={{ marginTop: '1rem' }}>
        <button className="btn btn--danger" type="button" onClick={logout}>
          <LogOut size={18} aria-hidden="true" /> Sair
        </button>
      </div>
    </Page>
  );
}
