📄 

---

README.md (completo)

```markdown
# PRÁXIUS — Legislação (Diário da República I Série)

Corpus da legislação angolana extraído do **Diário da República (I Série)** — a fonte primária e oficial — via o portal **DRO** (`https://dron.lexdata.ao`).

O objetivo é ter o texto integral dos diplomas publicados no DR, organizado por tipo/ano/número, com **um ficheiro `.md` por artigo** (padrão lexifina).

---

## Estrutura

```

praxius-legislacao/
├── .github/workflows/
│   ├── atualizar-do-dro.yml       ← baixa PDFs + extrai .txt (cron semanal)
│   ├── parse-dro.yml              ← corre o parser_dro.py (cron semanal)
│   └── estudar-pdf.yml            ← estudo das propriedades do PDF (one-off)
│
├── dr-2026-236.txt ... dr-2026-244.txt   ← 9 edições extraídas (texto limpo)
│
├── extrair_dro.py                 ← download + extração (pymupdf)
├── parser_dro.py                  ← parser (separação + artigos)
├── estudar_pdf.py                 ← estudo do PDF (one-off)
├── testar_dro.sh                  ← teste manual do DRO
│
├── decreto-presidencial/          ← .md dos Decretos Presidenciais
├── decreto-executivo/             ← .md dos Decretos Executivos
├── decreto-legislativo-presidencial/  ← .md dos Decretos Legislativos Presidenciais
├── decreto-lei/                   ← .md dos Decretos-Lei
├── decreto/                       ← .md dos Decretos
├── lei/                           ← .md das Leis
├── resolucao/                     ← .md das Resoluções
├── aviso/                         ← .md dos Avisos
├── instrutivo/                    ← .md dos Instrutivos
├── regulamento/                   ← .md dos Regulamentos
├── norma-regulamentar/            ← .md das Normas Regulamentares
├── rectificacao/                  ← .md das Rectificações
│
├── constituicao/                  ← (placeholder — ver "Constituição e Códigos")
├── codigos/                       ← (placeholder — ver "Constituição e Códigos")
│
├── README.md
├── .gitignore
├── corpus.json
├── tree_root.json
└── lastmodify.txt

```

### Estrutura por diploma

Cada diploma segue o padrão lexifina:

```

<tipo>/<ano>/<numero>-<tipo>/
├── README.md              ← título, data, tipo, número, ano, fonte
├── art-001.md             ← Artigo 1.º (título + texto)
├── art-002.md             ← Artigo 2.º
├── ...
├── preambulo.md           ← (vazio — extração futura)
└── formula-final.md       ← (vazio — extração futura)

```

**Exemplo** (Decreto Executivo n.º 482/26):
```

decreto-executivo/2026/482-decreto-executivo/
├── README.md
├── art-001.md             ← Artigo 1.º (Âmbito)
├── art-002.md
├── ...
└── art-009.md             ← Artigo 9.º (Responsabilidade)

```

---

## Fluxo de extração

```

1. DRO (PDF)
   ↓  extrair_dro.py (pymupdf)
2. dr-2026-XXX.txt  (texto limpo, com º/ç/ã corretos)
   ↓  parser_dro.py (normalizar + separar + extrair)
3. <tipo>/<ano>/<numero>-<tipo>/art-XXX.md

```

**Automação:**
- `atualizar-do-dro.yml` → passo 1→2 (cron semanal — domingo 3h UTC)
- `parse-dro.yml` → passo 2→3 (cron semanal)

---

## Scripts

### `extrair_dro.py` — extração (PDF → texto)

- Lista as edições do DRO (`/dr/i-serie/{ano}/{numero}/download`)
- Descarrega os PDFs
- Extrai o texto com **pymupdf** (encoding correto: `º, ç, ã, é`)
- Grava os `.txt` na raiz

**Porquê o pymupdf?** O `pdfplumber` e o `pypdf` devolvem `�` nos caracteres especiais (não leem o ToUnicode CMap das fontes do PDF do DRO). O **pymupdf** lê o CMap corretamente e devolve os caracteres certos.

### `parser_dro.py` — parser (texto → `.md`)

Corrigido em 27/12/2026 para resolver 5 causas raiz:

| # | Causa | Correção |
|---|---|---|
| 1 | Encoding `�` | `pymupdf` em vez de `pdfplumber`/`pypdf` |
| 2 | `\x08` (backspace) no sumário | Remover caracteres de controlo no `normalizar()` |
| 3 | Título + data na mesma linha | `RE_DIPLOMA_LINHA` → não juntar |
| 4 | Citações (`116/21`, `Lei 6/10`, `129/78`) apanhadas como diplomas | Filtrar por início de linha + vírgula |
| 5 | Rodapé da página do DR nos artigos | `limpar_rodape()` |

**Resultado:** 3 diplomas (237/26, 482/26, 483/26) + 15 artigos (3 + 9 + 3).

### `estudar_pdf.py` — estudo do PDF (one-off)

Estudo das propriedades do PDF (fontes, ToUnicode CMap, encoding) — foi o diagnóstico que revelou o problema do `�`. Output em `estudo_pdf.txt`.

### `testar_dro.sh` — teste manual

Verifica se o DRO responde e se os PDFs estão acessíveis (debug).

---

## Workflows (GitHub Actions)

| Workflow | Frequência | O que faz |
|---|---|---|
| **`atualizar-do-dro.yml`** | Cron semanal (domingo 3h UTC) | Corre o `extrair_dro.py`, descarrega PDFs novos, extrai `.txt`, commita |
| **`parse-dro.yml`** | Cron semanal | Corre o `parser_dro.py` nos `.txt`, gera os `.md`, commita |
| **`estudar-pdf.yml`** | Manual (workflow_dispatch) | Corre o `estudar_pdf.py` (one-off) |

**Disparar manualmente:**
```bash
export $(cat /path/to/.env | xargs)

curl -s -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/ftchiama/praxius-legislacao/actions/workflows/atualizar-do-dro.yml/dispatches" \
  -d '{"ref":"main"}'
```

---

Constituição e Códigos — o "promenor"

O que são

O praxius-legislacao tem duas pastas curadas à mão que não são geradas pelo parser:

Pasta Conteúdo Fonte Estado
constituicao/ Constituição da República de Angola (2021) DR I Série n.º 154, de 16/08/2021 ⚠️ Vazia (placeholder)
codigos/ Código Civil, Comercial, Penal, Processo Penal DR histórico + direito anterior ⚠️ Vazia (4 subpastas)

Porque o parser não as gera

1. Não estão no DRO de 2026 — o extrair_dro.py só baixa as edições de 2026 (nºs 236-244). A Constituição (2021) e os Códigos (2020 / 1966 / 1888) estão em edições históricas ou são direito anterior (fora do DRO).
2. "Lei Constitucional" não está no TIPOS — o parser reconhece Decreto Presidencial, Decreto Executivo, Lei, etc. — não Lei Constitucional. A Constituição nem seria apanhada (mesmo que estivesse num .txt).
3. Os Códigos são aprovados por "Lei" (ex.: Código Penal = Lei n.º 38/20) — o parser colocá-los-ia em lei/2020/38-lei/, não em codigos/.

Estado atual

· constituicao/ — vazia (nunca populada)
· codigos/ — 4 subpastas vazias (codigo-civil/, codigo-comercial/, codigo-penal/, codigo-processo-penal/)
· Nunca foram commitadas (o git status está clean — o git não commita pastas vazias)
· Não vão ser regeneradas pelos workflows

Decisão

Estas pastas são placeholders para o futuro — o praxius-legislacao é focado na extração automática do DRO (diplomas de 2026 em diante). A Constituição e os Códigos são direito fundamental curado à mão — não fazem parte do fluxo automático.

Opções:

· Remover as pastas vazias → repositório enxuto (só DRO)
· Manter como placeholders (com .gitkeep) → estrutura preparada para o futuro
· Popular com o conteúdo real → corpus completo (alinhado com a lexifina)

Estado atual: placeholders vazios (decisão pendente).

---

Fonte

· DRO — Diário da República Online (https://dron.lexdata.ao)
· Fonte primária — Diário da República (Imprensa Nacional)
· URL do PDF — https://dron.lexdata.ao/dr/i-serie/{ano}/{numero}/download

Licença

Os textos são oficiais da República de Angola (Diário da República, Imprensa Nacional).

---

Referências

· Padrão lexifina — estrutura de pastas <tipo>/<ano>/<numero>-<tipo>/art-XXX.md (inspirado no repositório lexifina/angola-law)
· DRO — https://dron.lexdata.ao
· Pymupdf — https://pymupdf.readthedocs.io/

```

---

## 📋 O que o README cobre

| Secção | Conteúdo |
|---|---|
| **Título + descrição** | O que é o repositório (corpus do DR via DRO) |
| **Estrutura** | Árvore completa + estrutura por diploma |
| **Fluxo de extração** | Diagrama DRO → `.txt` → `.md` |
| **Scripts** | `extrair_dro.py`, `parser_dro.py`, `estudar_pdf.py`, `testar_dro.sh` |
| **Workflows** | Os 3 workflows (cron + manual) |
| **Constituição e Códigos** | O "promenor" — o que são, porque o parser não os gera, estado atual, opções |
| **Fonte** | DRO + Imprensa Nacional |
| **Licença** | Textos oficiais de Angola |
| **Referências** | Padrão lexifina + DRO + pymupdf |

---

## 🎯 O "promenor" documentado

O README explica claramente:

1. **O que são** `constituicao/` e `codigos/` — pastas curadas à mão
2. **Porque o parser não as gera** — não estão no DRO de 2026 / "Lei Constitucional" não está no `TIPOS` / os Códigos são aprovados por "Lei"
3. **O estado atual** — vazias (placeholders), nunca commitadas, não vão ser regeneradas
4. **A decisão** — remover / manter / popular (o utilizador decide)

Assim, quem ler o README fica a saber **exatamente** o que esperar destas pastas — e não se surpreende com o facto de estarem vazias.

---

## 🚀 Próximo passo

**1. Gravar o README.md:**

```bash
cd /storage/emulated/0/ProjectosCodestudio/praxius-legislacao

cat > README.md << 'EOF'
# (colar o conteúdo acima)
EOF
```

Ou (mais fiável, no Pydroid) — abrir o README.md no editor, apagar tudo, colar o novo, salvar.

2. Confirmar que está correto:

```bash
head -20 README.md
wc -l README.md
```

3. Commit + push:

```bash
git add README.md
git commit -m "Docs: README completo — estrutura, fluxo, scripts, workflows, constituicao/codigos"
export $(cat /sdcard/ProjectosCodestudio/PRAXIUS/.env | xargs)
git push https://ftchiama:$TOKEN@github.com/ftchiama/praxius-legislacao.git main
```

4. Depois — disparar os workflows (os .yml):

```bash
export $(cat /sdcard/ProjectosCodestudio/PRAXIUS/.env | xargs)

# 1. Extrair os .txt
curl -s -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/ftchiama/praxius-legislacao/actions/workflows/atualizar-do-dro.yml/dispatches" \
  -d '{"ref":"main"}'

# 2. Ver o estado (esperar ~1-2 min)
curl -s -H "Authorization: Bearer $TOKEN" \
     -H "Accept: application/vnd.github+json" \
     "https://api.github.com/repos/ftchiama/praxius-legislacao/actions/workflows/atualizar-do-dro.yml/runs?per_page=1" \
  | grep -E '"id"|"status"|"conclusion"'
```

---

❓ Resumo

O README.md está pronto — cobre:

· ✅ O que é o repositório
· ✅ A estrutura completa
· ✅ O fluxo de extração
· ✅ Os scripts (com as correções)
· ✅ Os workflows
· ✅ O "promenor" das constituicao/ e codigos/ (o que são, porque o parser não os gera, estado atual, decisão)
· ✅ A fonte e a licença

Gravas o README → commit → push → disparas os workflows (.yml).

Cola-me o output do wc -l README.md (depois de gravar) e do git push. Depois avançamos com os workflows.

---
