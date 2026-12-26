# PRÁXIUS — Legislação (Diário da República I Série)

Corpus da legislação angolana extraído do **Diário da República (I Série)** — a fonte primária e oficial — via o portal **DRO** (`https://dron.lexdata.ao`).

## Estrutura

- `constituicao/` — a Constituição da República de Angola
- `codigos/` — os Códigos (civil, comercial, penal, processo penal)
- `leis/` — as leis (por ano/número)
- `decretos-presidenciais/` — os decretos presidenciais
- `decretos-executivos/` — os decretos executivos
- `decretos-legislativos-presidenciais/` — os decretos legislativos presidenciais
- `avisos/` — os avisos
- `regulamentos/` — os regulamentos
- `instrutivos/` — os instrutivos
- `normas-regulamentares/` — as normas regulamentares
- `rectificacoes/` — as rectificações
- `decretos/` — os decretos

## Fonte

- **DRO** — Diário da República Online (`https://dron.lexdata.ao`)
- **Fonte primária** — Diário da República (Imprensa Nacional)

## Atualização

O workflow `.github/workflows/atualizar-do-dro.yml` (cron semanal) vai ao DRO, extrai as edições novas, organiza os ficheiros e commita.

## Licença

Os textos são oficiais da República de Angola (Diário da República, Imprensa Nacional).
