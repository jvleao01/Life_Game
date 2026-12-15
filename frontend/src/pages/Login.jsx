import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import Page from '../components/Page';
import { useAuth } from '../context/AuthContext';

export default function Login() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ username: '', password: '', display_name: '', invite_code: '' });
  const [needsInvite, setNeedsInvite] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      if (mode === 'login') await login(form.username, form.password);
      else {
        const { invite_code, ...data } = form;
        await register(needsInvite ? { ...data, invite_code } : data);
      }
      navigate('/');
    } catch (err) {
      setError(err.message);
      if (mode === 'register' && err.status === 403) setNeedsInvite(true);
    } finally {
      setBusy(false);
    }
  }

  function switchMode() {
    setError('');
    if (mode === 'register') {
      setMode('login');
      return;
    }
    setMode('register');
    // Se a consulta falhar, o campo aparece quando o servidor recusar o cadastro.
    api('/auth/config')
      .then((config) => setNeedsInvite(Boolean(config?.invite_required)))
      .catch(() => {});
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
          <input value={form.username} onChange={update('username')} autoComplete="username" autoCapitalize="none" required minLength={3} maxLength={50} />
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

        {!isLogin && needsInvite && (
          <label className="field">
            <span>Código de convite</span>
            <input value={form.invite_code} onChange={update('invite_code')} autoCapitalize="none" autoComplete="off" required />
          </label>
        )}

        {error && <p className="error" role="alert">{error}</p>}

        <button className="btn btn--primary btn--block" type="submit" disabled={busy}>
          {isLogin ? 'Entrar' : 'Criar personagem'}
        </button>
        <button
          className="btn btn--ghost btn--block"
          type="button"
          onClick={switchMode}
        >
          {isLogin ? 'Criar conta' : 'Já tenho conta'}
        </button>
      </form>
    </Page>
  );
}
