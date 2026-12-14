# Life Game — Design

Data: 2026-12-14

## Intenção

Um "videogame da vida real": o personagem é o próprio usuário. Tarefas diárias (treino, cardio, descanso, leitura, estudo, tempo com a parceira) dão XP a atributos, o personagem sobe de nível. O objetivo é criar constância em hábitos que ajudam no crescimento pessoal e profissional. Inspiração: a mecânica de manutenção de atributos do GTA 6 (academia, alimentação, relacionamento).

## Objetivos

- Lista diária de tarefas ("missões"), cada uma ligada a um atributo e com valor de XP.
- Atributos com nível e barra de progresso; nível geral derivado dos atributos.
- Atributos caem devagar quando negligenciados (decisão do usuário).
- Usuário cria/edita tarefas e pode criar novos atributos.
- Funciona bem em computador e celular (responsivo).
- Tema escuro padrão, opção de tema claro.

## Não-objetivos (por enquanto)

- Não é um jogo de verdade (sem mundo 3D, sem personagem animado).
- Sem app nativo; é web responsivo.
- Sem recursos sociais/multiplayer.

## Anti-objetivos

- Emojis em qualquer lugar da interface.
- Queda de atributo agressiva a ponto de desmotivar (perder um nível inteiro por faltar um dia).
- Código preso ao MySQL que impeça migrar para hospedagem gratuita.

## Restrições

- Backend: Python.
- Frontend: JavaScript + React.
- Banco SQL: MySQL do XAMPP local; depois possível migração para PostgreSQL gratuito (Neon/Supabase).
- Ícones (sem emojis), com espaço para imagens personalizadas.
- Cores: fundo predominantemente preto; cada atributo com cor própria; demais botões azuis.

## Abordagens consideradas

1. **FastAPI + SQLAlchemy + React (Vite)** — escolhida. API REST tipada, documentação automática, SQLAlchemy permite trocar MySQL por PostgreSQL mudando só a URL de conexão.
2. Django + DRF + React — mais pronto (admin, auth), porém mais pesado e mais "mágico" para um projeto de uma pessoa.
3. Flask + SQL puro — simples, mas sem validação/tipagem e acoplado ao dialeto do MySQL.

Escolha aprovada pelo usuário na proposta inicial.

## Design

### Telas

- **Login/Cadastro**: usuário e senha.
- **Painel do personagem**: avatar (imagem enviada ou ícone padrão), nome, nível geral, barra de XP geral, sequência de dias (streak), cards dos atributos (ícone, cor, nível, barra).
- **Missões do dia**: lista das tarefas de hoje; marcar como concluída gera animação de "+XP" na cor do atributo. Desmarcar no mesmo dia desfaz.
- **Tarefas**: criar/editar/arquivar tarefas: nome, atributo, XP, recorrência (diária, dias da semana específicos, avulsa com data), ícone ou imagem opcional.
- **Atributos**: lista dos atributos; criar novo (nome, cor, ícone).
- **Histórico**: calendário com dias cumpridos e gráfico de evolução de XP por atributo.
- **Configurações**: tema claro/escuro, perfil/avatar.
- Navegação: barra lateral no computador, barra fixa inferior no celular.

### Atributos iniciais e cores (minha decisão, ajustável)

| Atributo | Melhora com | Cor |
|---|---|---|
| Saúde | exercícios físicos | vermelho `#EF4444` |
| Físico | cardio | laranja `#F97316` |
| Energia | descanso e alimentação | amarelo `#EAB308` |
| Mente | leitura, reflexão | roxo `#A855F7` |
| Foco | estudo e trabalho | verde `#22C55E` |
| Relacionamento | tempo, mensagens, presentes com a parceira | rosa `#EC4899` |

Botões gerais: azul `#3B82F6`. Ícones: biblioteca Lucide (lucide-react).

### Regras do jogo (minhas decisões, ajustáveis)

- **XP por tarefa**: definido pelo usuário (padrão 10; sugestões 5/10/20/40 por dificuldade).
- **Nível de atributo**: XP necessário para ir do nível n para n+1 = `100 * n^1.5` (arredondado). Nível 1 começa com 0 XP.
- **Nível geral**: média dos níveis dos atributos ativos (arredondada para baixo); o painel também exibe o XP total somado.
- **Streak**: dias seguidos com pelo menos 1 tarefa concluída. Bônus de XP: +5% por dia de streak, máximo +50%.
- **Queda lenta (decay)**: se um atributo passa mais de 2 dias sem nenhuma tarefa concluída, perde 2% do XP necessário para o nível atual por dia sem atividade (mínimo 1 XP). O XP pode ficar negativo dentro do nível, fazendo o atributo descer de nível, mas nunca abaixo do nível 1 / 0 XP. Um dia com tarefa naquele atributo zera o contador.
- **Aplicação do decay**: calculado de forma "preguiçosa" — ao carregar o painel, o backend aplica a queda de todos os dias pendentes desde o último cálculo e registra no histórico (assim funciona mesmo sem servidor rodando o tempo todo, inclusive em hospedagem gratuita que "dorme").
- **Dia**: baseado no fuso horário do usuário (padrão America/Sao_Paulo).

### Dados (tabelas)

- `users` (id, username, password_hash, display_name, avatar_path, theme, timezone, created_at, last_decay_date)
- `attributes` (id, user_id, name, color, icon, image_path, xp_total, level, last_activity_date, is_default, archived)
- `tasks` (id, user_id, attribute_id, title, xp, recurrence_type [daily|weekdays|once], weekdays [bitmask], due_date, icon, image_path, archived)
- `task_completions` (id, task_id, user_id, date, xp_awarded, created_at) — único por (task_id, date)
- `xp_events` (id, user_id, attribute_id, delta, reason [task|decay|undo], date, created_at) — histórico para gráficos

O XP atual de cada atributo é mantido em `attributes.xp_total` e também é reconstituível a partir de `xp_events`.

### Backend

- FastAPI, SQLAlchemy 2, Alembic (migrações), Pydantic, PyMySQL (driver MySQL), passlib/bcrypt, autenticação por JWT.
- Configuração por `.env` (`DATABASE_URL=mysql+pymysql://root:@localhost/life_game`).
- Lógica de jogo (curva de níveis, streak, decay) em módulo puro e testado com pytest.
- Uploads de imagem salvos em pasta local `uploads/` (trocável depois por storage externo).

### Frontend

- React + Vite, React Router, CSS com variáveis para temas (escuro/claro), lucide-react, Recharts para gráficos.
- Mobile-first, breakpoint para layout de desktop.
- Token JWT salvo no localStorage.

### Implantação futura (gratuita)

Frontend em Vercel/Netlify, backend em Render (plano grátis), banco PostgreSQL em Neon. Troca de banco = mudar `DATABASE_URL` + driver `psycopg`.

## Deixado para quem for construir

- Detalhes visuais finos (tipografia, espaçamentos, animações).
- Estrutura interna de pastas e componentes.
- Mensagens de erro e textos de interface (em português).
