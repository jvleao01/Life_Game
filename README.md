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
cd backend;  .venv\Scripts\pip install -r requirements-dev.txt; .venv\Scripts\python -m pytest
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

### Relacionamento a dois

- **Parceria:** em Atributos, convide o parceiro(a) pelo nome de usuário; quando ele aceita (no Painel), os dois passam a dividir um Relacionamento que começa do zero. Tarefas podem ser *Eu*, *Parceiro(a)* (um pede ao outro), *Juntos* (só conta quando os dois marcam) ou *Encontro* (basta um marcar, conta para os dois). Ao encerrar, cada um fica com uma cópia do atributo.
- **Calendário:** a aba mostra as tarefas do mês e os encontros do casal; é por lá que se marca um encontro.

## Colocar no ar de graça

O site e a API ficam no [Render](https://render.com) e os dados no [Neon](https://neon.com) (PostgreSQL).

1. **GitHub:** envie o projeto para um repositório **privado**.
2. **Neon:** crie um projeto na região *AWS US East 1 (N. Virginia)* e copie a *connection string*
   (`postgresql://...`). Ela contém a senha do banco: não publique nem mande para ninguém.
3. **Render:** em *New > Blueprint*, escolha o repositório. O arquivo `render.yaml` cria os dois serviços e o Render
   pede dois valores: `DATABASE_URL` (a connection string) e `INVITE_CODE` (um código que você inventa; só quem tiver
   o código consegue criar conta).
4. Confira os endereços criados. Se forem diferentes dos que estão no `render.yaml`, corrija `CORS_ORIGINS` e
   `VITE_API_URL` nele e envie de novo.

A API gratuita dorme após 15 minutos sem uso e leva cerca de 1 minuto para acordar; o app mostra um aviso. Os dados e
as imagens ficam no Neon e não são afetados.

## Backup, restauração e senha esquecida

Para os comandos do site, crie `backend\.env.site` com uma linha: `DATABASE_URL=<connection string do Neon>`.
O arquivo não vai para o git.

| O que fazer | Como |
|---|---|
| Baixar uma cópia dos dados do site | dois cliques em `backup_site.bat` |
| Baixar uma cópia dos dados deste computador | `python dados.py backup` |
| Restaurar um backup (só em banco vazio) | `python dados.py restaurar backups\ARQUIVO.json.gz --site` |
| Redefinir a senha de alguém | `python dados.py redefinir-senha USUARIO --site` |

Rode os comandos na pasta `backend`, com `.venv\Scripts\python` no lugar de `python`. Sem `--site`, eles usam o banco
deste computador. Os backups ficam em `backend\backups` e contêm todos os dados das contas: guarde com cuidado.
