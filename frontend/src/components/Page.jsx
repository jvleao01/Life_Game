import AnimatedContent from './AnimatedContent/AnimatedContent';

/**
 * Raiz de cada página: os blocos filhos (título, cards, listas) entram deslizando
 * da direita, um após o outro. Configuração do exemplo do AnimatedContent; dispara
 * na montagem (a página já está na tela), não na rolagem.
 */
export default function Page({ children, className = '' }) {
  return (
    <AnimatedContent
      className={`page-anim ${className}`.trim()}
      distance={100}
      direction="horizontal"
      duration={0.8}
      ease="power3.out"
      blur={0}
      stagger={0.08}
      threshold={0.1}
      trigger="mount"
    >
      {children}
    </AnimatedContent>
  );
}
