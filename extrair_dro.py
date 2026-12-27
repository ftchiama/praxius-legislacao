#!/usr/bin/env python3
"""
PRAXIUS — Extração do Diário da República (I Série) do DRO.
Lista as edições, descarrega os PDFs, extrai o texto com o pymupdf
(o melhor encoding — os caracteres especiais saem corretos) e organiza.
"""
import io
import re
import sys
from pathlib import Path
import requests
import fitz  # pymupdf

DRO_URL = "https://dron.lexdata.ao"
CLONE_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")


def listar_edicoes():
    response = requests.get(f"{DRO_URL}/", timeout=30)
    response.raise_for_status()
    urls = re.findall(r"/dr/i-serie/(\d{4})/(\d+)/download", response.text)
    edicoes = sorted(set((int(ano), int(num)) for ano, num in urls))
    return edicoes


def baixar_pdf(ano, numero):
    url = f"{DRO_URL}/dr/i-serie/{ano}/{numero}/download"
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    return response.content


def extrair_texto(pdf_bytes):
    """Extrai o texto do PDF com o pymupdf (encoding correto)."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    texto = ""
    for page in doc:
        texto += page.get_text() + "\n"
    doc.close()
    return texto


def main():
    print("A listar as edições do DRO...")
    edicoes = listar_edicoes()
    print(f"  {len(edicoes)} edições encontradas.")

    for ano, numero in edicoes:
        print(f"A processar {ano}/{numero}...")
        pdf_bytes = baixar_pdf(ano, numero)
        texto = extrair_texto(pdf_bytes)
        print(f"  PDF: {len(pdf_bytes)} bytes, texto: {len(texto)} chars.")
        out = CLONE_DIR / f"dr-{ano}-{numero}.txt"
        out.write_text(texto, encoding="utf-8")

    print("Concluído.")


if __name__ == "__main__":
    main()
