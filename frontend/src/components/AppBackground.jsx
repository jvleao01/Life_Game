import { useTheme } from '../context/ThemeContext';
import PlasmaWave from './PlasmaWave/PlasmaWave';

/**
 * Fundo animado fixo atrás de todas as telas (inclusive o login).
 * Configuração do exemplo do PlasmaWave, com opacidade reduzida para não competir com o
 * conteúdo e modo claro (vidro brilhante) quando o tema claro estiver ativo.
 */
export default function AppBackground() {
  const { theme } = useTheme();
  return (
    <div className="app-background" aria-hidden="true">
      <PlasmaWave
        colors={['#0a2aff', '#e0f2fe']}
        speed={1}
        bend1={1}
        bend2={0.5}
        thickness={0.3}
        glow={0.9}
        core={0.6}
        mouseInteraction
        opacity={0.55}
        lightMode={theme === 'light'}
        quality={0.75}
        dpr={1.5}
      />
    </div>
  );
}
