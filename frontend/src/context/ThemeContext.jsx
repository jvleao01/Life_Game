import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../api/client';
import { useAuth } from './AuthContext';

const THEME_KEY = 'lg_theme';
const ThemeContext = createContext({ theme: 'dark', toggleTheme: () => {} });

export function ThemeProvider({ children }) {
  const { user, setUser } = useAuth();
  const [theme, setTheme] = useState(() => localStorage.getItem(THEME_KEY) ?? 'dark');

  // O tema salvo no perfil vence o do navegador.
  useEffect(() => {
    if (user?.theme) setTheme(user.theme);
  }, [user?.theme]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(THEME_KEY, theme);
  }, [theme]);

  const toggleTheme = useCallback(async () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    if (user) {
      try {
        setUser(await api('/me', { method: 'PATCH', body: { theme: next } }));
      } catch {
        /* mantém o tema local mesmo se a API falhar */
      }
    }
  }, [theme, user, setUser]);

  return <ThemeContext.Provider value={{ theme, toggleTheme }}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}
