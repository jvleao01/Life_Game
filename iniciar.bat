@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Life Game - Inicializador
cd /d "%~dp0"

set "XAMPP=C:\xampp"
set "MYSQL_BIN=%XAMPP%\mysql\bin"
set "ROOT=%~dp0"
set "API_PORT=8010"

rem A porta do MySQL vem do my.ini do XAMPP (padrao 3306).
set "MYSQL_PORT=3306"
if exist "%MYSQL_BIN%\my.ini" (
    for /f "tokens=2 delims== " %%p in ('findstr /r /i /c:"^port *=" "%MYSQL_BIN%\my.ini"') do set "MYSQL_PORT=%%p"
)

echo ==================================================
echo                    LIFE GAME
echo ==================================================
echo.

rem ---------------------------------------------------------------
rem 1. Banco de dados (MySQL/MariaDB do XAMPP)
rem ---------------------------------------------------------------
call :porta_ativa %MYSQL_PORT%
if not errorlevel 1 (
    echo [Banco] Ja existe um MySQL rodando na porta %MYSQL_PORT%.
    goto :mysql_ok
)
if not exist "%MYSQL_BIN%\mysqld.exe" (
    echo [ERRO] MySQL do XAMPP nao encontrado em %MYSQL_BIN%.
    echo        Ajuste a variavel XAMPP no inicio deste arquivo.
    goto :falha
)
echo [Banco] Iniciando o MySQL do XAMPP...
start "Life Game - MySQL" /min "%MYSQL_BIN%\mysqld.exe" --defaults-file="%MYSQL_BIN%\my.ini" --standalone
for /l %%i in (1,1,30) do (
    call :porta_ativa %MYSQL_PORT%
    if not errorlevel 1 goto :mysql_ok
    timeout /t 1 /nobreak >nul
)
echo [ERRO] O MySQL nao respondeu em 30 segundos.
goto :falha

:mysql_ok

rem ---------------------------------------------------------------
rem 2. Backend (Python)
rem ---------------------------------------------------------------
cd /d "%ROOT%backend"
if not exist ".venv\Scripts\python.exe" (
    echo [Backend] Primeira execucao: criando ambiente Python...
    python -m venv .venv || goto :sem_python
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :falha
)
if not exist ".env" (
    echo [Backend] Criando backend\.env com uma chave secreta nova...
    ".venv\Scripts\python.exe" -c "import secrets,pathlib; pathlib.Path('.env').write_text('DATABASE_URL=mysql+pymysql://root:@localhost:%MYSQL_PORT%/life_game\nJWT_SECRET='+secrets.token_urlsafe(48)+'\n', encoding='utf-8')"
)

echo [Banco] Preparando o banco life_game...
".venv\Scripts\python.exe" criar_banco.py
if errorlevel 1 (
    echo.
    echo [Aviso] O MySQL recusou a conexao. Usando o banco local SQLite
    echo         ^(backend\life_game_local.db^) para o app abrir mesmo assim.
    echo         Para usar o MySQL, confira o DATABASE_URL em backend\.env.
    echo.
    rem Variavel de ambiente vence o .env e e herdada pelo backend iniciado abaixo.
    set "DATABASE_URL=sqlite:///life_game_local.db"
)
".venv\Scripts\alembic.exe" upgrade head >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Falha ao criar/atualizar as tabelas. Rode manualmente para ver o erro:
    echo        cd backend ^&^& .venv\Scripts\alembic upgrade head
    goto :falha
)
echo [Banco] Tabelas atualizadas.

call :porta_ativa %API_PORT%
if not errorlevel 1 (
    echo [Backend] Ja esta rodando na porta %API_PORT%.
) else (
    echo [Backend] Iniciando API em http://localhost:%API_PORT% ...
    start "Life Game - Backend" /min cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --port %API_PORT%"
)

rem ---------------------------------------------------------------
rem 3. Frontend (React)
rem ---------------------------------------------------------------
cd /d "%ROOT%frontend"
if not exist "node_modules" (
    echo [Frontend] Primeira execucao: instalando dependencias...
    call npm install --silent || goto :sem_node
)
call :porta_ativa 5173
if not errorlevel 1 (
    echo [Frontend] Ja esta rodando na porta 5173.
) else (
    echo [Frontend] Iniciando interface em http://localhost:5173 ...
    start "Life Game - Frontend" /min cmd /k "npm run dev"
)

rem ---------------------------------------------------------------
rem 4. Abrir no navegador
rem ---------------------------------------------------------------
for /l %%i in (1,1,30) do (
    call :porta_ativa 5173
    if not errorlevel 1 (
        call :porta_ativa %API_PORT%
        if not errorlevel 1 goto :abrir
    )
    timeout /t 1 /nobreak >nul
)
echo [Aviso] Os servidores demoraram para responder; abrindo mesmo assim.

:abrir
start "" "http://localhost:5173"
echo.
echo Tudo pronto. O Life Game abriu no navegador.
echo Para encerrar, feche as janelas "Life Game - Backend" e "Life Game - Frontend"
echo (e "Life Game - MySQL", se ela tiver sido aberta).
echo.
timeout /t 8 >nul
exit /b 0

rem ---------------------------------------------------------------
:porta_ativa
rem errorlevel 0 se ha algo escutando na porta %1 (IPv4 ou IPv6).
rem Usa o endereco remoto zerado em vez da palavra LISTENING, que muda com o idioma do Windows.
netstat -ano | findstr /r /c:":%~1  *0\.0\.0\.0:0 " /c:":%~1  *\[::\]:0 " >nul
exit /b %errorlevel%

:sem_python
echo [ERRO] Python nao encontrado. Instale o Python 3.11+ e marque "Add to PATH".
goto :falha

:sem_node
echo [ERRO] Node.js/npm nao encontrado. Instale o Node.js 20+.
goto :falha

:falha
echo.
echo Nao foi possivel iniciar o Life Game. Veja a mensagem acima.
pause
exit /b 1
