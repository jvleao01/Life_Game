# Relacionamento compartilhado — Design

Data: 2026-12-17

## Intenção

Último ajuste antes de fechar o projeto: o atributo **Relacionamento** deixa de ser só de uma pessoa e passa a ser do casal. Os dois usuários o veem e o alimentam juntos, com o mesmo nível e o mesmo XP. Assim o cuidado com a relação vira um objetivo comum: um pode pedir algo ao outro, há tarefas que só contam quando os dois fazem, e os encontros ficam marcados num calendário.

Isso muda um não-objetivo do design original ("sem recursos sociais"): passa a existir exatamente uma ligação social, entre duas contas, e só neste atributo.

## Objetivos

- Convite por nome de usuário; quando aceito, nasce um atributo Relacionamento **compartilhado**, totalmente visível e editável pelos dois.
- **XP começa do zero** no atributo do casal (decisão do usuário). O Relacionamento individual de cada um fica arquivado, com o histórico preservado.
- Tipos de tarefa no atributo compartilhado: *Eu*, *Parceiro(a)* (um pede ao outro), *Juntos* (só completa quando os dois marcam) e *Encontro* (com data; basta um marcar, conta para os dois).
- Bônus de dias seguidos aplicado também a essas tarefas.
- Nova aba **Calendário**: tarefas e encontros do mês; marcar encontro por ali.
- Encerrar a parceria.

## Não-objetivos

- Mais de um parceiro por pessoa, ou grupos.
- Compartilhar outros atributos além do Relacionamento.
- Notificações push/e-mail; o convite aparece só dentro do app.
- Chat ou mensagens entre os dois.

## Anti-objetivos

- Atributo compartilhado caindo em dobro (queda aplicada uma vez por usuário).
- XP de uma mesma tarefa contado duas vezes.
- Um parceiro ver ou mexer nos outros atributos/tarefas do outro.
- Emojis na interface (regra do projeto).

## Restrições

- Mesma pilha: FastAPI + SQLAlchemy 2 + Alembic, React + Vite. Funciona em SQLite (testes/local), MySQL (XAMPP) e PostgreSQL (Neon, produção). Nova migração `0003`.
- App já está no ar: a migração não pode quebrar dados existentes.
- Responsivo (celular e computador), tema escuro/claro, ícones Lucide.

## Abordagens consideradas

1. **Uma linha de atributo compartilhada + tabela de casal** — *escolhida*. Uma tabela `couples` liga os dois usuários e aponta para um único `Attribute`. As verificações de acesso passam a aceitar "dono **ou** membro do casal". XP e nível existem num lugar só, então não há sincronização.
2. **Cópias espelhadas** — cada usuário mantém sua linha de atributo e o servidor replica cada mudança na do parceiro. Mexe menos nas consultas, mas qualquer falha de sincronia deixa os dois com números diferentes, e a queda e o desfazer ficam frágeis.
3. **Modelo genérico de grupos** (atributos compartilháveis entre N pessoas) — mais flexível, mas é bem mais trabalho para um caso que é sempre de duas pessoas.

Escolhida a 1 por mim (o usuário delegou o "como"): é a única em que "completamente compartilhado" é verdade por construção.

## Design

### Convite e parceria

- Em **Atributos**, o card Relacionamento ganha "Convidar parceiro(a)": campo com o nome de usuário.
  - Erros: usuário inexistente, convidar a si mesmo, alguém já em parceria, convite pendente já existente.
- O convidado vê um aviso no **Painel**: "Ana quer compartilhar o Relacionamento" com **Aceitar** / **Recusar**. Quem convidou vê "Convite enviado para Bruno" com **Cancelar**.
- Ao aceitar (numa transação):
  1. Cria-se um novo `Attribute` Relacionamento (rosa `#EC4899`, ícone `Heart`, XP 0, nível 1), com `user_id` = quem convidou e ligado ao casal.
  2. O Relacionamento individual de cada um é arquivado (fica no histórico).
  3. As tarefas não arquivadas que cada um tinha no Relacionamento individual passam para o atributo do casal, como tarefas do tipo *Eu* do próprio criador. As conclusões antigas continuam apontando para o atributo antigo.
  4. Outros convites pendentes envolvendo os dois são cancelados.
- Toda nova parceria começa do zero, inclusive se o mesmo casal encerrar e voltar.
- **Encerrar parceria** (em Atributos, com confirmação): qualquer um pode encerrar. Cada um recebe de volta um Relacionamento individual novo **com o XP atual do casal**; as tarefas *Eu* voltam para o atributo de quem as criou; as tarefas *Parceiro(a)*, *Juntos* e *Encontro* são arquivadas. O atributo do casal é arquivado.

### Tipos de tarefa (campo "Para quem")

Só aparece no formulário de tarefa quando o atributo escolhido é o do casal. O padrão é *Eu*.

| Tipo | Aparece em Missões de | Quem marca | Quando conta |
|---|---|---|---|
| Eu | quem criou | quem criou | ao marcar |
| Parceiro(a) | o parceiro (etiqueta "pedida por Ana") | o parceiro | ao marcar |
| Juntos | os dois | cada um marca a sua parte | quando o segundo marca |
| Encontro | os dois | qualquer um | ao marcar; conta para os dois |

- Os dois podem editar ou arquivar qualquer tarefa do atributo do casal.
- **Encontro** é sempre uma tarefa avulsa com data e hora opcional (`due_time`). Não se repete.
- **Juntos** com uma das partes feita mostra "aguardando Bruno" para quem já marcou e "Ana já fez" para o outro.
- Tarefas *Juntos* e *Parceiro(a)* podem ser recorrentes como qualquer tarefa.

### XP e bônus de sequência

- Cada conclusão dá XP **uma vez** ao atributo do casal.
- Multiplicador: em *Eu* e *Parceiro(a)*, vale a sequência de quem fez. Em *Juntos* e *Encontro*, vale a **menor** sequência dos dois (incluindo o dia de hoje).
- Contar para a sequência: em *Juntos* e *Encontro*, o dia conta como ativo **para os dois**. Na *Juntos*, a parte marcada sozinha ainda não conta; o dia passa a contar quando a tarefa completa.
- Na tela Missões, o "próximo bônus" exibido continua sendo o pessoal.

### Desfazer (mesmo dia)

- *Eu* / *Parceiro(a)*: só quem marcou desfaz.
- *Juntos*: cada um pode desmarcar a própria parte. Se a tarefa já estava completa, o XP é retirado e ela volta a "aguardando".
- *Encontro*: qualquer um dos dois desfaz.

### Queda por inatividade

O atributo do casal sofre a queda uma vez só, controlada por um `last_decay_date` próprio do casal (e não pelo de cada usuário). Ela é processada quando qualquer um dos dois abre o app, com a mesma reserva idempotente já usada para o usuário. Atividade de qualquer um dos dois zera o contador.

### Calendário (aba nova)

- Rota `/calendario`, entra na navegação (barra lateral e barra inferior) com ícone `CalendarDays`.
- Grade do mês com setas para mês anterior/seguinte. Em cada dia aparecem marcadores das tarefas daquele dia (todas as do usuário, compartilhadas incluídas). Os encontros ficam destacados em rosa, com o título visível quando há espaço.
- Dias passados mostram feito ou não feito; dias futuros mostram o que está previsto.
- Ao tocar num dia, aparece a lista das tarefas do dia. Ali fica o botão **Marcar encontro** (título, data já preenchida, hora opcional, XP — padrão 20), que só aparece para quem está numa parceria.
- Tarefas diárias aparecem em todos os dias; para não poluir a grade, o dia mostra só a contagem, e os encontros aparecem por nome.
- É diferente do Histórico (que olha para trás); o Histórico não muda de propósito.

### Outras telas

- **Painel**: o card do Relacionamento compartilhado mostra o avatar/nome do parceiro. O nível geral e o XP total de cada um incluem o atributo do casal.
- **Histórico**: o gráfico do atributo do casal soma eventos de XP dos dois (a consulta atual filtra eventos por usuário; ela precisa filtrar pelos atributos ativos do usuário).

### Dados (proposta)

- `couple_invites` (id, from_user_id, to_user_id, status [pending|accepted|declined|cancelled], created_at)
- `couples` (id, user_a_id, user_b_id, attribute_id, last_decay_date, started_at, ended_at)
- `attributes.couple_id` (nulo para atributos individuais)
- `tasks`: `mode` [self|partner|together|date] (padrão `self`), `assignee_id` (para `partner`), `due_time` (para encontros)
- `task_completions`: deixa de ser único só por (task_id, date). Uma conclusão é a tarefa completa e dá XP uma vez. As marcações individuais de *Juntos* ficam numa tabela `task_marks` (task_id, user_id, date, único por esses três). Os créditos de dia ativo ficam em `completion_credits` (completion_id, user_id), para que "conta para os dois" entre na sequência de cada um.
- `active_days` do usuário passa a vir de `completion_credits` (as conclusões existentes ganham um crédito para o próprio usuário na migração).

## Deixado para quem for construir

- Estrutura interna de endpoints (sugestão: `/partner/invite`, `/partner/invites/{id}/accept|decline|cancel`, `/partner` DELETE, `/calendar?month=YYYY-MM`).
- Fusos diferentes entre os dois: cada um usa o "hoje" do próprio fuso; a sequência mínima usa o "hoje" de quem marcou. Minha decisão, porque o caso é raro.
- Textos, ícones e detalhes visuais.
- Atualização: sem tempo real; a tela do parceiro reflete as mudanças ao recarregar ou trocar de aba.
