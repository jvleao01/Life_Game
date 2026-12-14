import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(getToken()));

  const refreshUser = useCallback(async () => {
    const me = await api('/me');
    setUser(me);
    return me;
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    if (getToken()) {
      refreshUser()
        .catch(() => logout())
        .finally(() => setLoading(false));
    }
    const onLogout = () => setUser(null);
    window.addEventListener('lg:logout', onLogout);
    return () => window.removeEventListener('lg:logout', onLogout);
  }, [refreshUser, logout]);

  const login = useCallback(
    async (username, password) => {
      const { access_token } = await api('/auth/login', { method: 'POST', body: { username, password } });
      setToken(access_token);
      return refreshUser();
    },
    [refreshUser],
  );

  const register = useCallback(
    async (data) => {
      const { access_token } = await api('/auth/register', { method: 'POST', body: data });
      setToken(access_token);
      return refreshUser();
    },
    [refreshUser],
  );

  return (
    <AuthContext.Provider value={{ user, setUser, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
