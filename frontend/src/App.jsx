import { Navigate, Route, Routes } from 'react-router-dom';
import AppBackground from './components/AppBackground';
import Layout from './components/Layout';
import ServerWaking from './components/ServerWaking';
import { useAuth } from './context/AuthContext';
import Attributes from './pages/Attributes';
import Calendar from './pages/Calendar';
import Dashboard from './pages/Dashboard';
import History from './pages/History';
import Login from './pages/Login';
import Settings from './pages/Settings';
import Tasks from './pages/Tasks';
import Today from './pages/Today';

function Protected({ children }) {
  const { user, loading, offline, restoreSession } = useAuth();
  if (loading) return <p className="muted" style={{ padding: '2rem' }}>Carregando...</p>;
  if (offline) {
    return (
      <div className="offline">
        <h1>Servidor fora do ar</h1>
        <p className="muted">Seus dados estão salvos. Confira sua internet e tente de novo.</p>
        <button type="button" className="btn btn--primary" onClick={restoreSession}>Tentar de novo</button>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  const { user } = useAuth();
  return (
    <>
      <AppBackground />
      <ServerWaking />
      <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <Login />} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="hoje" element={<Today />} />
        <Route path="calendario" element={<Calendar />} />
        <Route path="tarefas" element={<Tasks />} />
        <Route path="atributos" element={<Attributes />} />
        <Route path="historico" element={<History />} />
        <Route path="ajustes" element={<Settings />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
