# Life Game

Uma lista de tarefas diárias que funciona como um videogame: cada tarefa concluída dá XP a um atributo do seu
personagem (Saúde, Físico, Energia, Mente, Foco, Relacionamento ou atributos que você criar). Os atributos sobem de
nível e caem devagar quando ficam esquecidos por mais de 2 dias.

- **Backend:** Python (FastAPI + SQLAlchemy), MySQL/MariaDB do XAMPP
- **Frontend:** React + Vite, responsivo (computador e celular), tema escuro e claro

Design: [docs/superpowers/specs/2026-12-14-life-game-design.md](docs/superpowers/specs/2026-12-14-life-game-design.md)

## Jeito rápido: iniciar.bat

Dê dois cliques em **`iniciar.bat`**. Ele liga o MySQL do XAMPP (se nenhum MySQL estiver rodando), cria o banco e
as tabelas, sobe o backend e o frontend em janelas minimizadas e abre o app no navegador. Na primeira vez também
instala as dependências (pode demorar alguns minutos). Para encerrar, feche as janelas "Life Game - ...".

Se o banco não conectar, confira o `DATABASE_URL` em `backend\.env` (usuário e senha do MySQL) ou veja a nota
sobre a porta do MySQL abaixo.

## Requisitos

- Python 3.11 ou superior
- Node.js 20 ou superior
- XAMPP com o MySQL ligado (ou qualquer MySQL/MariaDB)

## 1. Banco de dados

1. Abra o painel do XAMPP e clique em **Start** no MySQL.
2. Abra o phpMyAdmin (http://localhost/phpmyadmin), vá em **SQL** e rode:

   ```sql
   CREATE DATABASE life_game CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

> Se outro servidor MySQL já estiver usando a porta 3306 (por exemplo o serviço **MySQL80** do Windows), ou pare
> esse serviço para usar o do XAMPP, ou coloque o usuário e a senha dele no `DATABASE_URL` abaixo.

## 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
```

Edite o `backend/.env`:

```
DATABASE_URL=mysql+pymysql://root:SENHA@localhost/life_game
JWT_SECRET=<cole aqui o resultado de: python -c "import secrets; print(secrets.token_urlsafe(48))">
```

(No XAMPP padrão o root não tem senha: `mysql+pymysql://root:@localhost:3306/life_game`. Se o `my.ini` do XAMPP
usar outra porta, como 8000, troque o 3306 por ela.)

Crie as tabelas e suba o servidor:

```powershell
.venv\Scripts\alembic upgrade head
.venv\Scripts\uvicorn app.main:app --reload --port 8010
```

A API fica em http://localhost:8010 e a documentação interativa em http://localhost:8010/docs.

## 3. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Abra http://localhost:5173, crie sua conta e comece. Para testar no celular na mesma rede Wi-Fi, rode
`npm run dev -- --host`, crie um arquivo `frontend/.env.local` com `VITE_API_URL=http://<IP-do-PC>:8010` e
inclua `http://<IP-do-PC>:5173` em `CORS_ORIGINS` no `backend/.env`
(ex.: `CORS_ORIGINS=["http://localhost:5173","http://192.168.0.10:5173"]`).

## Testes

```powershell
cd backend;  .venv\Scripts\python -m pytest
cd frontend; npm test
```

Os testes do backend usam um banco SQLite em memória e não precisam do XAMPP.

## Regras do jogo

| Regra | Valor |
|---|---|
| XP para ir do nível n ao n+1 | `100 × n^1,5` (100, 283, 520, 800...) |
| Nível geral | média dos níveis dos atributos |
| Sequência de dias | +5% de XP por dia seguido com alguma tarefa, até +50% |
| Queda | após 2 dias sem tarefas de um atributo, ele perde por dia 2% do XP do nível atual (mínimo 1) |
| Dia | vira à meia-noite do fuso configurado (padrão São Paulo) |

A queda é calculada quando você abre o app, então nada precisa ficar rodando em segundo plano.

## Colocar no ar de graça

1. **Banco:** crie um PostgreSQL gratuito no [Neon](https://neon.tech).
2. **Backend:** publique a pasta `backend` no [Render](https://render.com) (Web Service, plano Free):
   - Build: `pip install -r requirements.txt psycopg[binary]`
   - Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Variáveis: `DATABASE_URL=postgresql+psycopg://...` (a URL do Neon), `JWT_SECRET=...`,
     `CORS_ORIGINS=["https://seu-app.vercel.app"]`
3. **Frontend:** publique a pasta `frontend` na [Vercel](https://vercel.com) ou [Netlify](https://netlify.com) com a
   variável `VITE_API_URL=https://seu-backend.onrender.com`. Configure o redirecionamento de todas as rotas para
   `index.html` (SPA).

Observação: no plano gratuito do Render os arquivos enviados (imagens) somem quando o servidor reinicia. Para manter
as imagens em produção, será preciso trocar a pasta `uploads/` por um armazenamento externo (ex.: Cloudinary).
