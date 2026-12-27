#!/usr/bin/env python3
"""
PRAXIUS — Parser do Diário da República (I Série) extraído do DRO.
Lê o .txt (o texto do PDF), normaliza, separa os diplomas, extrai os artigos
e organiza no padrão da lexifina.
"""
import re
import sys
from pathlib import Path


def normalizar(texto: str) -> str:
    """Normaliza o texto (já limpo pelo pymupdf)."""
    linhas = texto.splitlines()
    resultado = []
    i = 0
    while i < len(linhas):
        linha = linhas[i].rstrip()
        if (linha and i + 1 < len(linhas)
                and not linha.endswith((".", ":", ";", "!", "?"))
                and re.match(r"^[a-záàâãéêíóôõúç]", linhas[i + 1].lstrip())):
            resultado.append(linha + " " + linhas[i + 1].lstrip())
            i += 2
        else:
            resultado.append(linha)
            i += 1
    return "\n".join(resultado)


def separar_diplomas(texto: str) -> list[dict]:
    """Separa os diplomas do texto do DR."""
    padrao = re.compile(
        r"^(Decreto Presidencial|Decreto Executivo|Decreto Legislativo Presidencial|"
        r"Decreto-Lei|Decreto|Lei|Resolução|Aviso|Instrutivo|Regulamento|"
        r"Norma Regulamentar|Rectificação)\s+n\.º\s+(\d+)/(\d{2,4})",
        re.MULTILINE | re.IGNORECASE
    )

    matches = list(padrao.finditer(texto))
    if not matches:
        return []

    grupos = {}
    for idx, m in enumerate(matches):
        tipo = m.group(1).strip()
        numero = m.group(2)
        ano_curto = m.group(3)
        ano = int(ano_curto) if len(ano_curto) == 4 else 2000 + int(ano_curto)
        chave = (tipo, numero, ano)
        grupos.setdefault(chave, []).append((idx, m))

    diplomas = []
    for chave, lista in grupos.items():
        tipo, numero, ano = chave
        idx, m = lista[-1]
        inicio = m.start()
        proximos = [g[0][1].start() for g in grupos.values() if g[0][0] > idx]
        fim = min(proximos) if proximos else len(texto)
        bloco = texto[inicio:fim].strip()

        if "ARTIGO" not in bloco and "Artigo" not in bloco:
            continue

        primeira_linha = bloco.splitlines()[0].strip()
        primeira_linha = re.sub(r"\.{3,}.*$", "", primeira_linha).strip()
        primeira_linha = re.sub(r"\s+\d{4,5}\s*$", "", primeira_linha).strip()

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

    return diplomas


def extrair_artigos(texto_diploma: str) -> list[dict]:
    """Extrai os artigos (ARTIGO N.º) de um diploma."""
    padrao = re.compile(r"\bARTIGO\s+(\d+)\.º", re.MULTILINE)
    matches = list(padrao.finditer(texto_diploma))
    if not matches:
        return []

    artigos = []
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
        artigos.append({
            "numero": numero,
            "titulo": titulo,
            "texto": corpo,
        })

    return artigos


def organizar(diploma: dict, artigos: list[dict], output_dir: Path):
    """Organiza um diploma no padrão da lexifina."""
    tipo = re.sub(r"[^a-z0-9-]", "-", diploma["tipo"].lower().replace(" ", "-").replace("º", "")).strip("-")
    slug = f"{diploma['numero']}-{tipo}"

    pasta = output_dir / tipo / str(diploma["ano"]) / slug
    pasta.mkdir(parents=True, exist_ok=True)

    readme = f"""# {diploma['titulo']}

{diploma['data'] or ''}

- **Tipo:** {diploma['tipo']}
- **Número:** {diploma['numero']}/{diploma['ano']}
- **Ano:** {diploma['ano']}
- **Fonte:** Diário da República (I Série) — DRO
"""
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

    texto = input_file.read_text(encoding="utf-8", errors="ignore")
    texto = normalizar(texto)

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
