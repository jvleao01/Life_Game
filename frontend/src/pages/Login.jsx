import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Page from '../components/Page';
import { useAuth } from '../context/AuthContext';

export default function Login() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ username: '', password: '', display_name: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      if (mode === 'login') await login(form.username, form.password);
      else await register(form);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const isLogin = mode === 'login';
  return (
    <Page className="auth">
      <form className="card auth__card" onSubmit={submit}>
        <div className="auth__header">
          <span className="nav__logo" aria-hidden="true">LG</span>
          <h1>Life Game</h1>
          <p className="muted">{isLogin ? 'Continue sua jornada' : 'Crie seu personagem'}</p>
        </div>

        <label className="field">
          <span>Usuário</span>
          <input value={form.username} onChange={update('username')} autoComplete="username" required minLength={3} />
        </label>
        {!isLogin && (
          <label className="field">
            <span>Nome de exibição</span>
            <input value={form.display_name} onChange={update('display_name')} required />
          </label>
        )}
        <label className="field">
          <span>Senha</span>
          <input
            type="password"
            value={form.password}
            onChange={update('password')}
            autoComplete={isLogin ? 'current-password' : 'new-password'}
            required
            minLength={isLogin ? 1 : 6}
          />
        </label>

        {error && <p className="error" role="alert">{error}</p>}

        <button className="btn btn--primary btn--block" type="submit" disabled={busy}>
          {isLogin ? 'Entrar' : 'Criar personagem'}
        </button>
        <button
          className="btn btn--ghost btn--block"
          type="button"
          onClick={() => {
            setMode(isLogin ? 'register' : 'login');
            setError('');
          }}
        >
          {isLogin ? 'Criar conta' : 'Já tenho conta'}
        </button>
      </form>
    </Page>
  );
}
