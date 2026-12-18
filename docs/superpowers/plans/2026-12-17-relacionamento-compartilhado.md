# Relacionamento compartilhado — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Permitir que duas contas compartilhem o atributo Relacionamento (por convite), com tarefas Eu / Parceiro(a) / Juntos / Encontro, bônus de sequência, queda única e uma nova aba Calendário.

**Architecture:** Uma tabela `couples` liga os dois usuários a **uma única linha** de `attributes` (o atributo do casal). As verificações de acesso passam a aceitar "dono ou membro do casal ativo". As conclusões continuam sendo uma por tarefa por dia (XP uma vez). Os dias ativos para a sequência passam a vir de `completion_credits`, que dá crédito aos dois nas tarefas Juntos e Encontro. As marcações parciais de Juntos ficam em `task_marks`.

**Tech Stack:** FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, pytest; React 19 + Vite, React Router 7, lucide-react, Vitest + Testing Library.

**Spec:** `docs/superpowers/specs/2026-12-17-relacionamento-compartilhado-design.md`

## Global Constraints

- O XP do atributo do casal começa em 0 a cada nova parceria, inclusive quando o mesmo casal volta.
- Uma pessoa tem no máximo um parceiro(a); só o Relacionamento é compartilhado.
- A migração precisa funcionar em SQLite, MySQL e PostgreSQL, sem perder dados existentes (o app está no ar; o Render roda `alembic upgrade head` ao subir).
- Uma tarefa dá XP no máximo uma vez por dia (`uq_completion_task_date` continua valendo).
- Textos da interface em português; sem emojis; ícones Lucide; cor do atributo do casal `#EC4899`, ícone `Heart`.
- O XP padrão de um Encontro é 20.
- A semana do calendário começa na segunda (igual a `WEEKDAY_BITS`).

**Desvio consciente do spec:** o spec propunha `attributes.couple_id`. Este plano não usa a coluna, porque ela criaria uma referência circular com `couples.attribute_id`. O atributo é compartilhado quando seu id é o `attribute_id` de um casal ativo. O spec também dizia que `task_completions` deixaria de ser única por (task_id, date). Ela continua única, porque cada tarefa completa uma vez por dia, inclusive a Juntos.

## Review Focus

1. **Os dois marcam a mesma Juntos quase juntos.** Deve sair exatamente uma conclusão. Se o `commit` bater no `IntegrityError`, o segundo recebe a tarefa como concluída, sem erro e sem XP em dobro. Teste: `test_together_second_mark_after_completion_is_noop` (Task 5).
2. **Um parceiro tenta concluir pela API uma tarefa "Eu" do outro.** Deve receber 404, e nenhum XP entra. Teste: `test_partner_cannot_complete_others_self_task` (Task 5).
3. **O convite é aceito depois de quem convidou entrar em outra parceria.** Deve receber 409, e nada muda. Teste: `test_accept_fails_if_inviter_already_paired` (Task 2).
4. **Os dois abrem o app no mesmo dia depois de uma semana parados.** A queda do atributo do casal acontece uma vez só. Teste: `test_couple_decay_applied_once` (Task 6).
5. **Depois do fim da parceria, alguém acessa uma tarefa Juntos antiga pelo id.** Deve receber 404, e a tarefa não aparece em Missões. Teste: `test_after_end_shared_tasks_gone` (Task 7).

---

## Estrutura de arquivos

Backend (`backend/`):
- Modificar `app/models.py`: `Couple`, `CoupleInvite`, `TaskMark`, `CompletionCredit`; colunas novas em `Task`.
- Criar `alembic/versions/0003_couples.py`.
- Criar `app/services/couple.py`: regras de parceria (convite, aceite, fim, consultas de acesso).
- Criar `app/routers/partner.py` e `app/routers/calendar.py`; registrar em `app/main.py`.
- Modificar `app/routers/common.py`, `app/routers/attributes.py`, `app/routers/tasks.py`, `app/routers/today.py`, `app/routers/dashboard.py`, `app/routers/history.py`, `app/services/progress.py`, `app/schemas.py`.
- Testes: `tests/test_migrations.py`, `tests/test_partner.py`, `tests/test_couple_progress.py`, `tests/test_calendar.py`; fixture `couple` em `tests/conftest.py`.

Frontend (`frontend/src/`):
- Criar `components/PartnerPanel.jsx`, `components/InviteBanner.jsx`, `pages/Calendar.jsx`.
- Modificar `components/AttributeCard.jsx`, `pages/Attributes.jsx`, `pages/Dashboard.jsx`, `pages/Tasks.jsx`, `pages/Today.jsx`, `components/Layout.jsx`, `App.jsx`, `styles/` (CSS do calendário e etiquetas).
- Testes: `__tests__/PartnerPanel.test.jsx`, `__tests__/InviteBanner.test.jsx`, `__tests__/Calendar.test.jsx`, mais casos em `Tasks.test.jsx` e `Today.test.jsx`.

Comandos:
- Backend: `cd backend && .venv\Scripts\python -m pytest -q`
- Frontend: `cd frontend && npm test` e `npm run build`

---

### Task 1: Modelos e migração 0003

**Files:**
- Modify: `backend/app/models.py`
- Create: `backend/alembic/versions/0003_couples.py`
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Produces:
  - `CoupleInvite(id, from_user_id: FK users, to_user_id: FK users, status: String(10) ['pending'|'accepted'|'declined'|'cancelled'], created_at)`
  - `Couple(id, user_a_id: FK users  # quem convidou, user_b_id: FK users, attribute_id: FK attributes, last_decay_date: Date | None, started_at: DateTime(tz), ended_at: DateTime(tz) | None)`
  - `Task.mode: String(10)`, padrão `"self"` e `server_default="self"`, com valores `self|partner|together|date`; `Task.assignee_id: FK users | None`; `Task.due_time: String(5) | None` (formato `"HH:MM"`)
  - `TaskMark(id, task_id: FK tasks, user_id: FK users, date: Date)`, com `UniqueConstraint("task_id", "user_id", "date", name="uq_mark_task_user_date")`
  - `CompletionCredit(id, completion_id: FK task_completions, user_id: FK users (index), date: Date (index))`, com `UniqueConstraint("completion_id", "user_id", name="uq_credit_completion_user")`

- [ ] **Step 1: Escrever o teste de migração que falha**

`tests/test_migrations.py`: usa `alembic.command` com `Config("alembic.ini")` e faz `monkeypatch.setattr(settings, "database_url", f"sqlite:///{tmp_path/'m.db'}")`. O teste `test_0003_backfills_credits_and_mode`:
1. `command.upgrade(cfg, "0002")`;
2. com SQL puro, insere 1 user, 1 attribute, 1 task e 1 task_completion (date `2026-12-10`);
3. `command.upgrade(cfg, "head")`;
4. `assert` que `completion_credits` tem exatamente uma linha `(completion_id, user_id, date)` igual à da conclusão, e que `tasks.mode == "self"`;
5. `command.downgrade(cfg, "0002")` roda sem erro.

- [ ] **Step 2: Rodar e ver falhar**

Run: `.venv\Scripts\python -m pytest tests/test_migrations.py -q`
Expected: FAIL (revisão `head` = 0002; não há tabela `completion_credits`).

- [ ] **Step 3: Implementar os modelos e `0003_couples.py`**

Migração escrita à mão (`down_revision = "0002"`). Ela cria as quatro tabelas e adiciona as colunas de `tasks` dentro de `op.batch_alter_table("tasks")`, necessário para o SQLite. O backfill roda depois:
`INSERT INTO completion_credits (completion_id, user_id, date) SELECT id, user_id, date FROM task_completions`.
O downgrade remove na ordem inversa.

- [ ] **Step 4: Rodar a suíte inteira**

Run: `.venv\Scripts\python -m pytest -q`
Expected: tudo PASS (os testes antigos usam `create_all` e não podem quebrar).

- [ ] **Step 5: Commit**

```bash
git add backend/app/models.py backend/alembic/versions/0003_couples.py backend/tests/test_migrations.py
git commit -m "feat: tabelas de casal, convites, marcas e creditos"
```

---

### Task 2: Convite e aceite (serviço + rotas)

**Files:**
- Create: `backend/app/services/couple.py`, `backend/app/routers/partner.py`
- Modify: `backend/app/schemas.py`, `backend/app/main.py`, `backend/tests/conftest.py`
- Test: `backend/tests/test_partner.py`

**Interfaces:**
- Consumes: modelos da Task 1.
- Produces (`app/services/couple.py`):
  - `active_couple(db, user: User) -> Couple | None`, onde `ended_at is None` e o usuário é `user_a` ou `user_b`
  - `partner_id(couple: Couple, user: User) -> int`
  - `shared_attribute_id(db, user: User) -> int | None`
  - `personal_relationship(db, user: User) -> Attribute | None`: atributo não arquivado com `is_default` e `name` igual a "relacionamento" (sem diferenciar maiúsculas); se não houver, o `is_default` não arquivado de maior id; se não houver nenhum, `None`.
  - `send_invite(db, user, username: str) -> CoupleInvite`
  - `accept_invite(db, user, invite_id: int, today: date) -> Couple`
  - `decline_invite(db, user, invite_id) -> None`; `cancel_invite(db, user, invite_id) -> None`
- Produces (schemas): `InviteIn{username: str (1..50)}`, `PartnerBrief{id, display_name, avatar_path}`, `InviteOut{id, from_name, to_name, created_at}`, `PartnerOut{partner: PartnerBrief | None, attribute_id: int | None, incoming: list[InviteOut], outgoing: InviteOut | None}`
- Produces (rotas): `GET /partner -> PartnerOut`; `POST /partner/invite -> 201 InviteOut`; `POST /partner/invites/{id}/accept -> PartnerOut`; `POST /partner/invites/{id}/decline -> 204`; `POST /partner/invites/{id}/cancel -> 204`
- Produces (conftest): a fixture `couple(client)` registra `joao` e `maria`, João convida, Maria aceita, e ela devolve `(joao_client, maria_client)`, dois `AuthedClient`.

Regras do `send_invite`:
- 404 "Usuário não encontrado".
- 400 "Você não pode convidar a si mesmo".
- 409 "Você já tem um parceiro(a)".
- 409 "Essa pessoa já tem um parceiro(a)".
- 409 "Já existe um convite pendente", quando já há convite pendente entre os dois, em qualquer direção.

Regras do `accept_invite`:
- Só o destinatário, com o convite em `pending`; senão 404.
- Revalida que nenhum dos dois está em parceria; senão 409.
- Em uma transação:
  - cria o `Attribute(user_id=from_user, name="Relacionamento", color="#EC4899", icon="Heart", xp_total=0, level=1, is_default=True, last_activity_date=today)`;
  - arquiva o `personal_relationship` de cada um;
  - move as tarefas não arquivadas desses dois atributos para o novo atributo (`mode` continua `self`);
  - cria o `Couple(last_decay_date=today - 1 dia)`;
  - marca o convite como `accepted` e os demais `pending` envolvendo os dois como `cancelled`.

- [ ] **Step 1: Escrever os testes que falham** (`tests/test_partner.py`)
  - `test_invite_and_accept_creates_shared_attribute_at_zero`: João tem 150 XP no Relacionamento antes. Depois do aceite, o `GET /attributes` dos dois traz um único "Relacionamento" de mesmo `id` com `xp_total == 0`, e o `GET /partner` de cada um mostra o outro em `partner`.
  - `test_accept_moves_existing_relationship_tasks`: a tarefa que Maria tinha no Relacionamento aparece em `GET /tasks` dos dois, com `attribute_id` igual ao do casal.
  - `test_invite_errors`: usuário inexistente → 404; a si mesmo → 400; convite duplicado → 409; convidar quem já tem parceiro → 409.
  - `test_accept_fails_if_inviter_already_paired`: João convida Maria e Ana; Ana aceita; Maria aceita → 409, e o `GET /partner` de Maria segue sem parceiro.
  - `test_decline_and_cancel`: recusar deixa `incoming` vazio; cancelar deixa `outgoing` como `None`; quem não é destinatário não aceita (404).
  - `test_new_couple_starts_at_zero_again`: fica para a Task 7, depois que encerrar existir.

- [ ] **Step 2: Rodar e ver falhar**

Run: `.venv\Scripts\python -m pytest tests/test_partner.py -q` → FAIL (404 em `/partner`).

- [ ] **Step 3: Implementar o serviço, os schemas, o router, `main.py` e a fixture `couple`**

Para que `GET /attributes` e `GET /tasks` mostrem o atributo e as tarefas do casal à parceira, esta task já ajusta as duas consultas:
- `progress.active_attributes`: `user_id == user.id OR id == shared_attribute_id(...)`.
- Listagem de tarefas: `user_id == user.id OR attribute_id == shared_attribute_id(...)`.

O restante do acesso fica na Task 3.

- [ ] **Step 4: Rodar** `pytest tests/test_partner.py -q` e depois a suíte inteira → PASS.

- [ ] **Step 5: Commit** `feat: convite e aceite de parceria`

---

### Task 3: Acesso ao atributo e às tarefas do casal

**Files:**
- Modify: `backend/app/routers/common.py`, `backend/app/routers/tasks.py`, `backend/app/routers/attributes.py`, `backend/app/routers/dashboard.py`, `backend/app/schemas.py`
- Test: `backend/tests/test_partner.py` (mais casos)

**Interfaces:**
- Consumes: `shared_attribute_id`, `active_couple`, `partner_id` (Task 2).
- Produces:
  - `owned_attribute` e `owned_task` aceitam o membro do casal ativo quando `attr.id` (ou `task.attribute_id`) é o atributo do casal.
  - `AttributeOut.build(attr, partner_name: str | None = None)` ganha os campos `shared: bool` (`partner_name is not None`) e `partner_name: str | None`.
  - O helper `attribute_out_list(db, user) -> list[AttributeOut]` em `app/routers/common.py`, usado por `/attributes` e `/dashboard`, preenche `partner_name` no atributo do casal.
  - `TaskIn` ganha `mode: Literal["self", "partner", "together", "date"] = "self"` e `due_time: str | None` (padrão `^([01]\d|2[0-3]):[0-5]\d$`).
  - `TaskOut` ganha `mode: str`, `assignee_id: int | None` e `due_time: str | None`.
  - Ao criar ou editar uma tarefa:
    - `mode != "self"` exige que o atributo seja o do casal; senão 400 "Esse tipo de tarefa só existe no atributo do casal".
    - `mode == "date"` exige `recurrence_type == "once"`; senão 400 "Encontro precisa de uma data".
    - `mode == "partner"` define `assignee_id = partner_id(...)`; os outros modos definem `assignee_id = None`.
    - `due_time` só é guardado quando `mode == "date"`.
    - Na edição, `task.user_id` não muda (quem criou continua dono).

- [ ] **Step 1: Escrever os testes que falham**
  - `test_both_partners_can_edit_shared_task`: Maria faz PATCH numa tarefa do casal criada por João → 200.
  - `test_shared_attribute_shows_partner_name`: o `GET /dashboard` de João tem o atributo com `shared is True` e `partner_name == "Maria"`; os outros atributos têm `shared is False`.
  - `test_task_mode_validation`: `mode="together"` num atributo pessoal → 400; `mode="date"` com `daily` → 400; `mode="partner"` criado por João → `assignee_id` = id da Maria.
  - `test_partner_cannot_see_other_personal_attributes`: Maria faz PATCH em `/attributes/{Mente do João}` → 404; o `GET /tasks` de Maria não traz tarefas pessoais do João.

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira → PASS.**
- [ ] **Step 5: Commit** `feat: acesso compartilhado e tipos de tarefa do casal`

---

### Task 4: Créditos de dia ativo (sequência por créditos)

**Files:**
- Modify: `backend/app/services/progress.py`, `backend/app/routers/history.py`
- Test: `backend/tests/test_progress.py` (os testes existentes continuam passando) e `backend/tests/test_couple_progress.py` (novo)

**Interfaces:**
- Produces:
  - `active_days(db, user) -> set[date]` passa a ler `CompletionCredit.date` com `user_id == user.id`.
  - `complete_task` sempre cria os créditos da conclusão (por enquanto, só para quem concluiu).
  - `undo_completion` apaga os créditos da conclusão antes de apagá-la.
  - `completions_on(db, task_ids: list[int], day: date) -> dict[int, TaskCompletion]` passa a filtrar por tarefa, não por usuário (para enxergar conclusões do parceiro).
  - No histórico, `completion_days` conta os créditos do usuário por dia, e `series` filtra `XpEvent.attribute_id` pelos ids de `active_attributes` (não por `user_id`).

- [ ] **Step 1: Escrever o teste que falha**

`test_history_series_includes_partner_xp` (em `test_couple_progress.py`, com a fixture `couple`): Maria conclui uma tarefa Eu de 20 XP no atributo do casal. O `GET /history?days=1` de **João** mostra esse atributo com 21 XP (bônus de 1 dia) no último ponto da série.

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira → PASS** (os testes de sequência existentes não mudam de resultado).
- [ ] **Step 5: Commit** `refactor: sequencia por creditos e historico por atributo`

---

### Task 5: Concluir e desfazer por tipo de tarefa

**Files:**
- Modify: `backend/app/services/progress.py`, `backend/app/routers/today.py`, `backend/app/schemas.py`
- Test: `backend/tests/test_couple_progress.py`

**Interfaces:**
- Consumes: `active_couple`, `partner_id` (Task 2); créditos (Task 4).
- Produces:
  - `is_actor(task: Task, user: User) -> bool`:
    - `self` → `task.user_id == user.id`;
    - `partner` → `task.assignee_id == user.id`;
    - `together` e `date` → `True` (a visibilidade já garante que a tarefa é do casal).
  - `due_tasks(db, user, day)` passa a considerar as tarefas visíveis (próprias e do casal), filtradas por `is_actor` e `is_due`.
  - Resultado de `complete_task(db, user, task_id, today)`: o `@dataclass CompleteResult(xp_awarded: int | None, waiting: bool, attribute: Attribute)`.
  - Schemas:
    - `CompleteOut{xp_awarded: int | None, waiting: bool = False, attribute: AttributeOut}`;
    - `TodayTask` ganha `requested_by: str | None` (nome de quem criou, se `mode == "partner"`), `my_mark: bool` e `partner_mark: bool`;
    - `TodayOut` ganha `partner_name: str | None`.

Regras do `complete_task`:
- Quem não é ator recebe 404, inclusive na tarefa Eu do parceiro.
- `together`:
  - cria a `TaskMark` do usuário (se já existir → 409 "Você já marcou esta tarefa hoje");
  - se o parceiro ainda não marcou hoje, faz commit e devolve `waiting=True, xp_awarded=None`;
  - se o parceiro já marcou, conclui;
  - se já existe conclusão de hoje (corrida), não faz nada e devolve `waiting=False` com o `xp_awarded` dela.
- Multiplicador:
  - em `self` e `partner`, a sequência de quem conclui (com hoje incluído);
  - em `together` e `date`, `min(current_streak(active_days(u) | {today}, today) for u in (user, parceiro))`.
- Créditos: `self` e `partner` → [quem concluiu]; `together` e `date` → [os dois]. Todos com `date=today`.
- `TaskCompletion.user_id` é quem concluiu.

Regras do `undo_completion`:
- `self` e `partner`: só `completion.user_id == user.id`; senão 404.
- `date`: qualquer membro do casal.
- `together`: apaga a `TaskMark` do usuário (se não houver → 404); se havia conclusão hoje, desfaz XP, créditos e conclusão.
- A resposta segue `UndoOut`.

- [ ] **Step 1: Escrever os testes que falham** (`test_couple_progress.py`, fixture `couple`, relógio falso como em `test_progress.py`)
  - `test_partner_task_appears_only_for_assignee`: João cria `mode="partner"`; o `/today` de Maria traz a tarefa com `requested_by == "Joao"`; o de João não traz.
  - `test_partner_cannot_complete_others_self_task`: Maria faz POST `/today/{tarefa Eu do João}/complete` → 404; `xp_total` do casal continua 0.
  - `test_together_waits_for_both`: João marca → `waiting is True` e `xp_awarded is None`, `xp_total` 0; Maria marca → `xp_awarded == 21` (task xp 20, sequência 1) e `xp_total == 21`; o `/today` dos dois mostra `completed is True`.
  - `test_together_second_mark_after_completion_is_noop`: depois que os dois marcaram, um POST repetido de João → 409, e `xp_total` continua 21.
  - `test_together_counts_streak_for_both_only_when_complete`: João marca sozinho → o `/dashboard` de João mostra `streak == 0`; Maria marca → os dois mostram `streak == 1`.
  - `test_together_uses_lower_streak`: João com 3 dias seguidos de tarefas pessoais e Maria com 0; a Juntos de 20 XP dá `round(20 * 1.05) == 21` (sequência mínima 1 com hoje).
  - `test_date_one_marks_counts_for_both`: um Encontro de hoje (`recurrence_type="once"`, `due_date=hoje`, `due_time="20:00"`) é concluído por Maria; os dois veem `completed`; o `streak` de João passa a 1; João pode desfazer → `xp_total` volta a 0.
  - `test_undo_together_reverts_award`: depois da Juntos completa, Maria desfaz → `xp_total == 0`, o `/today` de João mostra `completed False, my_mark True, partner_mark False`.

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar.** No `IntegrityError` da conclusão `together`, fazer `rollback` e devolver a conclusão existente com `waiting=False`.
- [ ] **Step 4: Rodar a suíte inteira → PASS.**
- [ ] **Step 5: Commit** `feat: concluir e desfazer tarefas do casal`

---

### Task 6: Queda única do atributo do casal

**Files:**
- Modify: `backend/app/services/progress.py`
- Test: `backend/tests/test_couple_progress.py`

**Interfaces:**
- Produces:
  - `apply_couple_decay(db, couple: Couple, today: date) -> None`: mesmo algoritmo e mesma reserva idempotente de `apply_decay`, mas com `couple.last_decay_date`. O `XpEvent.user_id` é `couple.user_a_id`.
  - `apply_decay(db, user, today)` pula o atributo do casal no laço do usuário e, no fim, chama `apply_couple_decay` se houver casal ativo. Ele roda mesmo quando a queda do próprio usuário já foi processada hoje.

- [ ] **Step 1: Escrever o teste que falha**

`test_couple_decay_applied_once`:
1. Define o XP do casal em 500, com `last_activity_date` 10 dias atrás.
2. Avança o relógio 1 dia.
3. Os dois chamam `GET /dashboard`.
4. A soma dos `XpEvent` com `reason="decay"` desse atributo é igual a `-sum(loss for _, loss in decay_losses(500, last, start, today))`, ou seja, calculada **uma vez**.

- [ ] **Step 2: Rodar e ver falhar** (perda em dobro ou nenhuma).
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira → PASS.**
- [ ] **Step 5: Commit** `fix: queda do atributo do casal aplicada uma vez`

---

### Task 7: Encerrar parceria

**Files:**
- Modify: `backend/app/services/couple.py`, `backend/app/routers/partner.py`
- Test: `backend/tests/test_partner.py`

**Interfaces:**
- Produces:
  - `end_couple(db, user, today) -> None`; se o usuário não tem parceria → 404.
  - Rota `DELETE /partner -> 204`.

Regras, em uma transação:
1. Para cada membro, cria uma cópia pessoal do atributo do casal: `Attribute(user_id=membro, name, color, icon, image_path, xp_total, level, last_activity_date, is_default=True)`.
2. Move para essa cópia as tarefas `mode == "self"` não arquivadas do casal com `user_id == membro`.
3. Arquiva as tarefas `partner`, `together` e `date` do casal.
4. Arquiva o atributo do casal.
5. Define `couple.ended_at = utcnow()`.

- [ ] **Step 1: Escrever os testes que falham**
  - `test_end_gives_each_a_copy_with_current_xp`: o casal está com 42 XP; João encerra; o `/attributes` dos dois traz um Relacionamento **diferente** para cada um, ambos com `xp_total == 42`; o `/partner` dos dois mostra `partner is None`.
  - `test_after_end_shared_tasks_gone`: a Juntos antiga deixa de aparecer no `/today` dos dois; PATCH nela → 404; a tarefa Eu de João segue no `/tasks` dele, apontando para a cópia de João.
  - `test_new_couple_starts_at_zero_again`: depois de encerrar, João convida Maria de novo e ela aceita; o novo atributo do casal tem `xp_total == 0`.

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira → PASS.**
- [ ] **Step 5: Commit** `feat: encerrar parceria`

---

### Task 8: Endpoint do calendário

**Files:**
- Create: `backend/app/routers/calendar.py`
- Modify: `backend/app/schemas.py`, `backend/app/main.py`
- Test: `backend/tests/test_calendar.py`

**Interfaces:**
- Consumes: `due_tasks`, `completions_on` (Tasks 4–5), `active_couple`, `shared_attribute_id`.
- Produces:
  - `GET /calendar?month=YYYY-MM` (Query com `pattern=r"^\d{4}-(0[1-9]|1[0-2])$"`; inválido → 422) → `CalendarOut{month: str, has_partner: bool, couple_attribute_id: int | None, days: list[CalendarDay]}`
  - `CalendarDay{date, tasks: list[CalendarTask]}`, um por dia do mês
  - `CalendarTask{id, title, mode, color, due_time: str | None, completed: bool}`
  - As tarefas de cada dia vêm de `due_tasks(db, user, dia)`. `completed` = existe conclusão da tarefa naquele dia. A `color` é a do atributo da tarefa.
  - O Encontro é criado pelo `POST /tasks` existente (`mode="date"`); não há rota nova para isso.

- [ ] **Step 1: Escrever os testes que falham**
  - `test_calendar_month_shape`: `GET /calendar?month=2026-12` → 31 dias, o primeiro `2026-12-01`; uma tarefa diária aparece nos 31.
  - `test_calendar_shows_date_on_its_day_for_both`: Encontro em `2026-12-24 20:00` criado por Maria aparece só no dia 24, com `due_time "20:00"`, no calendário dos dois.
  - `test_calendar_marks_completed_past_day`: tarefa concluída hoje → `completed is True` no dia de hoje.
  - `test_calendar_bad_month`: `month=2026-13` → 422.
  - `test_calendar_partner_flags`: sem parceria, `has_partner is False` e `couple_attribute_id is None`; com parceria, `True` e o id do atributo do casal.

- [ ] **Step 2: Rodar e ver falhar.** **Step 3: Implementar.** **Step 4: Rodar a suíte inteira → PASS.**
- [ ] **Step 5: Commit** `feat: endpoint do calendario`

---

### Task 9: Telas de parceria (convite, aceite, card do casal)

**Files:**
- Create: `frontend/src/components/PartnerPanel.jsx`, `frontend/src/components/InviteBanner.jsx`
- Modify: `frontend/src/pages/Attributes.jsx`, `frontend/src/pages/Dashboard.jsx`, `frontend/src/components/AttributeCard.jsx`, CSS em `frontend/src/styles/`
- Test: `frontend/src/__tests__/PartnerPanel.test.jsx`, `frontend/src/__tests__/InviteBanner.test.jsx`, `frontend/src/__tests__/AttributeCard.test.jsx`

**Interfaces:**
- Consumes: as rotas `/partner` (Tasks 2 e 7) e `AttributeOut.partner_name` (Task 3).
- Produces:
  - `<PartnerPanel onChange={fn} />`, que carrega o `GET /partner` e tem três estados:
    - **sem parceria e sem convite enviado:** campo "Nome de usuário do parceiro(a)" e botão "Convidar" (`POST /partner/invite {username}`);
    - **convite enviado:** texto "Convite enviado para {to_name}" e botão "Cancelar convite";
    - **com parceria:** texto "Compartilhando o Relacionamento com {display_name}" e botão "Encerrar parceria", com `window.confirm("Encerrar a parceria? Cada um fica com uma cópia do atributo.")` → `DELETE /partner`.
    - Erros da API aparecem em `<p className="error" role="alert">`. Depois de qualquer ação, chama `onChange()` e recarrega.
  - `<InviteBanner onAccepted={fn} />`: para cada convite em `incoming`, um card "{from_name} quer compartilhar o Relacionamento" com os botões "Aceitar" e "Recusar". Sem convites, não renderiza nada.
  - `AttributeCard`: quando `attribute.partner_name` existe, mostra "com {partner_name}" (`className="attr-card__partner muted"`) abaixo do XP.
  - `PartnerPanel` fica no topo de `Attributes.jsx`; `InviteBanner` fica no topo de `Dashboard.jsx` (recarrega o painel ao aceitar).

- [ ] **Step 1: Escrever os testes que falham** (mock de `api` como nos testes existentes)
  - PartnerPanel: digitar "maria" e clicar "Convidar" chama `api('/partner/invite', { method: 'POST', body: { username: 'maria' } })`; com `outgoing`, mostra "Convite enviado para Maria"; com `partner`, o confirm aceito chama `api('/partner', { method: 'DELETE' })`; com erro 409, mostra a mensagem.
  - InviteBanner: "Aceitar" chama `api('/partner/invites/7/accept', { method: 'POST' })` e `onAccepted`; com `incoming` vazio, o container fica vazio.
  - AttributeCard: com `partner_name: 'Maria'`, mostra "com Maria".

- [ ] **Step 2: `npm test` → FAIL.** **Step 3: Implementar.** **Step 4: `npm test` → PASS.**
- [ ] **Step 5: Commit** `feat: telas de convite e parceria`

---

### Task 10: Tipos de tarefa no formulário e em Missões

**Files:**
- Modify: `frontend/src/pages/Tasks.jsx`, `frontend/src/pages/Today.jsx`, CSS
- Test: `frontend/src/__tests__/Tasks.test.jsx`, `frontend/src/__tests__/Today.test.jsx`

**Interfaces:**
- Consumes: `TaskIn.mode/due_time`, `TaskOut.mode`, `AttributeOut.shared`, `TodayTask.requested_by/my_mark/partner_mark`, `TodayOut.partner_name`, `CompleteOut.waiting`.
- Produces (o que se vê na tela):

  **Formulário de tarefa (Tasks)**
  - O grupo "Para quem" usa os mesmos botões `aria-pressed` da recorrência: *Eu*, *Parceiro(a)*, *Juntos*, *Encontro* (`self|partner|together|date`). Ele só aparece quando o atributo escolhido tem `shared: true`.
  - Ao trocar para um atributo não compartilhado, `mode` volta a `self`.
  - Com *Encontro*: os botões de recorrência somem, `recurrence_type` fica `once`, e aparecem os campos "Data" e "Hora (opcional)" (`input type="time"`). O XP sugerido passa a 20 se o campo ainda estiver no padrão 10.
  - O body enviado inclui `mode` e `due_time` (ou `null`).

  **Lista de tarefas (Tasks)**
  - Tarefas com `mode != "self"` mostram uma etiqueta: "Para parceiro(a)", "Juntos" ou "Encontro".

  **Missões do dia (Today)**
  - Linha de detalhe por tipo:
    - `partner` → "pedida por {requested_by}";
    - `together` com `my_mark && !completed` → "aguardando {partner_name}";
    - `together` com `partner_mark && !my_mark` → "{partner_name} já fez";
    - `date` com `due_time` → "às {due_time}".
  - Na `together`, a caixa marcada segue `my_mark`, e desmarcar chama o DELETE de sempre.
  - Quando o POST devolve `waiting: true`, a tela define `my_mark: true` e não mostra toast. Quando devolve `xp_awarded`, segue o fluxo atual.

- [ ] **Step 1: Escrever os testes que falham**
  - Tasks: com um atributo `shared: true` escolhido, aparece o grupo "Para quem"; escolher "Encontro", preencher a data e salvar envia `mode: 'date', recurrence_type: 'once', due_time: '20:00'`; com um atributo não compartilhado, o grupo não existe.
  - Today: uma tarefa `partner` mostra "pedida por Maria"; marcar uma `together` com resposta `{ waiting: true, xp_awarded: null }` deixa a caixa marcada, mostra "aguardando Maria" e não mostra "+XP".

- [ ] **Step 2: FAIL. Step 3: Implementar. Step 4: `npm test` → PASS.**
- [ ] **Step 5: Commit** `feat: tipos de tarefa do casal no formulario e em missoes`

---

### Task 11: Aba Calendário

**Files:**
- Create: `frontend/src/pages/Calendar.jsx`
- Modify: `frontend/src/App.jsx`, `frontend/src/components/Layout.jsx`, CSS, `frontend/src/__tests__/Layout.test.jsx` (se ele contar itens)
- Test: `frontend/src/__tests__/Calendar.test.jsx`

**Interfaces:**
- Consumes: `GET /calendar?month=YYYY-MM` (Task 8) e `POST /tasks` com `mode: 'date'`.
- Produces (o que se vê na tela):

  **Rota e navegação**
  - Rota `/calendario`, com `{ label: 'Calendário', href: '/calendario', Icon: CalendarDays }` logo depois de "Hoje" em `PAGES`.
  - Com 7 pílulas, a barra inferior precisa caber em 320px de largura. Ajuste o `--pn-x` (hoje 12px) e corrija o comentário que fala em "6 pílulas".

  **Cabeçalho e grade do mês**
  - Cabeçalho: nome do mês em português ("Dezembro de 2026") e botões "Mês anterior" e "Próximo mês" (`aria-label`). O mês inicial é o atual.
  - Grade de 7 colunas, Seg a Dom; os dias do mês anterior ficam em branco.
  - Cada dia é um `<button>` com `aria-label` no formato "24 de dezembro, 3 tarefas".
  - Dentro do dia: o número, a contagem de tarefas que não são Encontro (`cal-day__count`) e os títulos dos Encontros (`cal-day__date`, cor `#EC4899`). O dia de hoje tem destaque.

  **Painel do dia selecionado**
  - Abre no dia de hoje.
  - Mostra a lista das tarefas daquele dia, com estado feito/não feito e a hora dos Encontros.
  - Se `has_partner`, mostra o botão "Marcar encontro".

  **Modal "Marcar encontro"**
  - Campos: Título, Data (já preenchida com o dia selecionado), Hora (opcional) e XP (20).
  - Ao salvar, chama `POST /tasks` com `{ title, attribute_id: couple_attribute_id, xp, recurrence_type: 'once', due_date, due_time, mode: 'date', weekdays: 0 }` e recarrega o mês.

- [ ] **Step 1: Escrever os testes que falham** (`Calendar.test.jsx`, com o relógio do Vitest fixado em `2026-12-17`)
  - Mostra "Dezembro de 2026" e chama `api('/calendar?month=2026-12')`; "Próximo mês" chama `api('/calendar?month=2027-01')`.
  - Um Encontro "Jantar" no dia 24 aparece dentro do botão do dia 24.
  - Clicar no dia 24 lista "Jantar" com "20:00".
  - Com `has_partner: false`, não há o botão "Marcar encontro"; com `true`, o fluxo do modal envia o body esperado.

- [ ] **Step 2: FAIL. Step 3: Implementar. Step 4: `npm test` → PASS.**
- [ ] **Step 5: Commit** `feat: aba calendario`

---

### Task 12: Verificação final

- [ ] **Step 1:** `cd backend && .venv\Scripts\python -m pytest -q` → tudo PASS.
- [ ] **Step 2:** `cd frontend && npm test && npm run build` → PASS e build sem erros.
- [ ] **Step 3:** Migração num banco de cópia: `DATABASE_URL=sqlite:///<scratch>/copia.db` rodando `alembic upgrade head` desde zero → sem erro.
- [ ] **Step 4:** Rodar o app (`iniciar.bat` ou a skill `run`) com duas contas em duas janelas (uma anônima) e percorrer o fluxo:
  1. convidar e aceitar;
  2. confirmar o XP zerado;
  3. criar uma tarefa Parceiro(a) e vê-la na outra conta;
  4. marcar uma Juntos (aguardando, depois concluída);
  5. marcar um encontro pelo calendário e concluí-lo pela outra conta;
  6. encerrar a parceria.
  
  Conferir também a barra inferior em 320px.
- [ ] **Step 5:** Anotar no README a aba Calendário e o convite de parceria (uma linha cada) e fazer o commit `docs: parceria e calendario no README`.
