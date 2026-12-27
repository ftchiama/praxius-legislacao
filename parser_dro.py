#!/usr/bin/env python3
"""
PRAXIUS — Parser do Diário da República (I Série) extraído do DRO.
Lê o .txt, normaliza (remove caracteres de controlo), separa os diplomas
reais (exclui citações), extrai os artigos (limpa o rodapé da página) e
organiza no padrão lexifina.
"""
import re
import sys
from pathlib import Path

TIPOS = (
    "Decreto Presidencial",
    "Decreto Executivo",
    "Decreto Legislativo Presidencial",
    "Decreto-Lei",
    "Decreto",
    "Lei",
    "Resolução",
    "Aviso",
    "Instrutivo",
    "Regulamento",
    "Norma Regulamentar",
    "Rectificação",
)

# Para o normalizar(): detectar linha que é título de diploma
RE_DIPLOMA_LINHA = re.compile(
    r"^(?:" + "|".join(TIPOS) + r")\s+n\.º\s+\d+/\d{2,4}",
    re.IGNORECASE,
)

# Para o separar_diplomas(): match completo
RE_DIPLOMA = re.compile(
    r"^(?:" + "|".join(TIPOS) + r")\s+n\.º\s+(\d+)/(\d{2,4})",
    re.MULTILINE | re.IGNORECASE,
)

# Artigos: ARTIGO 1.º (aceita 1.º ou 1 º)
RE_ARTIGO = re.compile(r"\bARTIGO\s+(\d+)\s*\.?\s*º", re.MULTILINE)

# Rodapé/cabeçalho da página do DR (2 formatos: 3 linhas ou 1 linha)
RE_RODAPE = re.compile(
    r"(?:DIÁRIO DA REPÚBLICA\s*\n?"
    r"(?:DE\s+\d{1,2}\s+DE\s+\w+\s+DE\s+\d{4}\s*\n?)?"
    r"(?:\s*I\s*S[ÉE]RIE,?\s*N\.?\s*º\s*\d+\s*\|?\s*\d{0,6}\s*\n?)"
    r"|"
    r"DIÁRIO DA REPÚBLICA DE\s+\d{1,2}\s+DE\s+\w+\s+DE\s+\d{4}\s+"
    r"I\s*S[ÉE]RIE,?\s*N\.?\s*º\s*\d+\s*\|?\s*\d{0,6})",
)


def limpar_rodape(texto: str) -> str:
    """Remove o rodapé/cabeçalho da página do DR do texto."""
    texto = RE_RODAPE.sub("\n", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def normalizar(texto: str) -> str:
    """Remove caracteres de controlo, \xa0, e junta linhas quebradas (exceto títulos)."""
    # 1. Remover caracteres de controlo (exceto \n, \t) — elimina o \x08 do sumário
    texto = "".join(c for c in texto if c in "\n\t" or ord(c) >= 32)
    # 2. \xa0 → espaço normal
    texto = texto.replace("\xa0", " ")

    linhas = texto.splitlines()
    resultado = []
    i = 0
    while i < len(linhas):
        linha = linhas[i].rstrip()
        # Título de diploma → NÃO juntar com a linha seguinte (a data)
        if linha and RE_DIPLOMA_LINHA.match(linha):
            resultado.append(linha)
            i += 1
            continue
        # Juntar linhas quebradas (a próxima começa por minúscula e a atual não termina em pontuação)
        if (linha and i + 1 < len(linhas)
                and not linha.endswith((".", ":", ";", "!", "?"))
                and re.match(r"^[a-záàâãéêíóôõúç]", linhas[i + 1].lstrip())):
            resultado.append(linha + " " + linhas[i + 1].lstrip())
            i += 2
        else:
            resultado.append(linha)
            i += 1
    return "\n".join(resultado)


def _e_inicio_de_linha(texto: str, pos: int) -> bool:
    """True se pos está no início de uma linha."""
    return pos == 0 or texto[pos - 1] == "\n"


def _e_citacao(texto: str, fim_match: int) -> bool:
    """True se depois do match vem uma vírgula (típico de citação: '116/21, de 5 de Maio')."""
    depois = texto[fim_match:fim_match + 30].lstrip()
    return depois.startswith(",")


def separar_diplomas(texto: str) -> list[dict]:
    """Separa os diplomas reais do texto (exclui sumário e citações)."""
    # 1. Todos os matches no início de linha
    todos_matches = [m for m in RE_DIPLOMA.finditer(texto)
                     if _e_inicio_de_linha(texto, m.start())]

    # 2. Filtrar citações (vírgula depois do número)
    reais = [m for m in todos_matches if not _e_citacao(texto, m.end())]

    if not reais:
        return []

    # 3. Agrupar por (tipo, numero, ano) — último match de cada grupo = corpo (não sumário)
    grupos: dict[tuple, list] = {}
    for idx, m in enumerate(reais):
        tipo = m.group(0).split(" n.º")[0].strip()
        numero = m.group(1)
        ano_curto = m.group(2)
        ano = int(ano_curto) if len(ano_curto) == 4 else 2000 + int(ano_curto)
        chave = (tipo, numero, ano)
        grupos.setdefault(chave, []).append((idx, m))

    # 4. Ordenar todos os matches reais por posição (para calcular o fim de cada bloco)
    reais_sorted = sorted(enumerate(reais), key=lambda x: x[1].start())
    pos_to_rank = {m.start(): rank for rank, (_, m) in enumerate(reais_sorted)}

    diplomas = []
    for chave, lista in grupos.items():
        tipo, numero, ano = chave
        idx_ultimo, m = lista[-1]  # último = corpo (não sumário)
        inicio = m.start()
        rank = pos_to_rank[inicio]
        # Fim = próximo match REAL (não citação) após este
        if rank + 1 < len(reais_sorted):
            fim = reais_sorted[rank + 1][1].start()
        else:
            fim = len(texto)
        bloco = texto[inicio:fim].strip()

        # Bloco tem ARTIGO? (diplomas reais têm; citações e sumário não)
        if not RE_ARTIGO.search(bloco):
            continue

        primeira_linha = bloco.splitlines()[0].strip()
        # Limpar pontos e número de página do título (defensivo)
        primeira_linha = re.sub(r"\.{3,}.*$", "", primeira_linha).strip()
        primeira_linha = re.sub(r"\s+\d{4,5}\s*$", "", primeira_linha).strip()

        # Data (linha seguinte "de 24 de Dezembro")
        linhas = bloco.splitlines()
        data = None
        if len(linhas) > 1:
            m_data = re.match(r"^de\s+(\d{1,2})\s+de\s+(\w+)", linhas[1].strip())
            if m_data:
                data = linhas[1].strip()

        diplomas.append({
            "tipo": tipo,
            "numero": numero,
            "ano": ano,
            "titulo": primeira_linha,
            "data": data,
            "texto": bloco,
        })

    # Ordenar por posição no texto
    diplomas.sort(key=lambda d: texto.find(d["titulo"]))
    return diplomas


def extrair_artigos(texto_diploma: str) -> list[dict]:
    """Extrai os artigos (ARTIGO N.º) de um diploma (limpa o rodapé da página)."""
    artigos = []
    matches = list(RE_ARTIGO.finditer(texto_diploma))
    for idx, m in enumerate(matches):
        numero = int(m.group(1))
        inicio = m.start()
        fim = matches[idx + 1].start() if idx + 1 < len(matches) else len(texto_diploma)
        bloco = texto_diploma[inicio:fim].strip()

        linhas = bloco.splitlines()
        titulo = None
        corpo_inicio = 1
        if len(linhas) > 1:
            m_titulo = re.match(r"^\((.+)\)$", linhas[1].strip())
            if m_titulo:
                titulo = m_titulo.group(1).strip()
                corpo_inicio = 2

        corpo = "\n".join(linhas[corpo_inicio:]).strip()
        corpo = limpar_rodape(corpo)  # ← remove rodapé/cabeçalho da página
        artigos.append({"numero": numero, "titulo": titulo, "texto": corpo})
    return artigos


def organizar(diploma: dict, artigos: list[dict], output_dir: Path) -> Path:
    """Organiza um diploma no padrão lexifina."""
    tipo_slug = re.sub(r"[^a-z0-9-]", "-",
                       diploma["tipo"].lower().replace(" ", "-").replace("º", "")).strip("-")
    slug = f"{diploma['numero']}-{tipo_slug}"
    pasta = output_dir / tipo_slug / str(diploma["ano"]) / slug
    pasta.mkdir(parents=True, exist_ok=True)

    readme = (
        f"# {diploma['titulo']}\n\n"
        f"{diploma['data'] or ''}\n\n"
        f"- **Tipo:** {diploma['tipo']}\n"
        f"- **Número:** {diploma['numero']}/{diploma['ano']}\n"
        f"- **Ano:** {diploma['ano']}\n"
        f"- **Fonte:** Diário da República (I Série) — DRO\n"
    )
    (pasta / "README.md").write_text(readme, encoding="utf-8")
    (pasta / "preambulo.md").write_text("", encoding="utf-8")

    for art in artigos:
        nome = f"art-{art['numero']:03d}.md"
        conteudo = f"# Artigo {art['numero']}.º"
        if art["titulo"]:
            conteudo += f" ({art['titulo']})"
        conteudo += f"\n\n{art['texto']}\n"
        (pasta / nome).write_text(conteudo, encoding="utf-8")

    (pasta / "formula-final.md").write_text("", encoding="utf-8")
    return pasta


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 parser_dro.py <ficheiro.txt>", file=sys.stderr)
        sys.exit(1)

    input_file = Path(sys.argv[1])
    if not input_file.exists():
        print(f"ERRO: {input_file} não existe.", file=sys.stderr)
        sys.exit(1)

    texto = normalizar(input_file.read_text(encoding="utf-8", errors="ignore"))

    print(f"A separar os diplomas de {input_file.name}...")
    diplomas = separar_diplomas(texto)
    print(f"  {len(diplomas)} diplomas encontrados.")

    output_dir = input_file.parent
    for d in diplomas:
        print(f"  → {d['titulo']} ({d['data']})")
        artigos = extrair_artigos(d["texto"])
        print(f"     {len(artigos)} artigos.")
        pasta = organizar(d, artigos, output_dir)
        print(f"     → {pasta}")

    print("Concluído.")


if __name__ == "__main__":
    main()