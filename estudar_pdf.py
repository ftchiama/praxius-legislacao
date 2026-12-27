#!/usr/bin/env python3
"""
PRAXIUS — Estudo do PDF do DRO (as fontes, o encoding, o ToUnicode CMap).
Baixa o PDF, lê as propriedades, e mostra o que os extratores (pdfplumber, pymupdf)
devolvem para os caracteres especiais (º, ç, ã).
"""
import io
import re
import sys
from pathlib import Path
import requests

OUT = Path("estudo_pdf.txt")

DRO_URL = "https://dron.lexdata.ao"
PDF_URL = f"{DRO_URL}/dr/i-serie/2026/244/download"


def escrever(texto: str):
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(texto + "\n")


def secao(titulo: str):
    escrever("")
    escrever("=" * 80)
    escrever(f"== {titulo}")
    escrever("=" * 80)
    escrever("")


def main():
    OUT.write_text("", encoding="utf-8")
    escrever(f"ESTUDO DO PDF — {PDF_URL}")
    escrever(f"Gerado em: {__import__('datetime').datetime.utcnow().isoformat()}")

    # 1. Baixar o PDF
    secao("1. BAIXAR O PDF")
    resp = requests.get(PDF_URL, timeout=120)
    resp.raise_for_status()
    pdf_bytes = resp.content
    escrever(f"PDF: {len(pdf_bytes)} bytes")
    escrever(f"Primeiros bytes: {pdf_bytes[:20]!r}")

    # 2. Ver o cabeçalho do PDF (o encoding, a versão)
    secao("2. CABEÇALHO DO PDF")
    escrever(pdf_bytes[:500].decode("latin-1", errors="ignore"))

    # 3. Ler as fontes (o pdfplumber)
    secao("3. AS FONTES (pdfplumber)")
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            escrever(f"Páginas: {len(pdf.pages)}")
            page = pdf.pages[0]
            escrever(f"Fontes: {page.fonts}")
            escrever("")
            escrever("Chars (primeiros 30):")
            for char in page.chars[:30]:
                escrever(f"  {char['text']!r} | {char['fontname']} | {char.get('matrix')}")
    except Exception as e:
        escrever(f"ERRO (pdfplumber): {e}")

    # 4. Ler os caracteres (o pdfplumber) — o º
    secao("4. OS CARACTERES ESPECIAIS (pdfplumber)")
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            page = pdf.pages[0]
            texto = page.extract_text() or ""
            escrever("Texto (primeiros 500 chars):")
            escrever(texto[:500])
            escrever("")
            # Ver os caracteres especiais (º, ç, ã)
            especiais = [c for c in texto if ord(c) > 127]
            escrever(f"Caracteres especiais (ord > 127): {len(especiais)}")
            for c in especiais[:20]:
                escrever(f"  {c!r} (ord={ord(c)}, hex={hex(ord(c))})")
    except Exception as e:
        escrever(f"ERRO (pdfplumber): {e}")

    # 5. Ler com o pymupdf (se estiver instalado)
    secao("5. O PYMUPDF (fitz) — se instalado")
    try:
        import fitz
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        escrever(f"Páginas: {doc.page_count}")
        page = doc[0]
        texto = page.get_text()
        escrever("Texto (primeiros 500 chars):")
        escrever(texto[:500])
        escrever("")
        especiais = [c for c in texto if ord(c) > 127]
        escrever(f"Caracteres especiais (ord > 127): {len(especiais)}")
        for c in especiais[:20]:
            escrever(f"  {c!r} (ord={ord(c)}, hex={hex(ord(c))})")
        doc.close()
    except ImportError:
        escrever("pymupdf não instalado (pular)")
    except Exception as e:
        escrever(f"ERRO (pymupdf): {e}")

    # 6. Ler com o pypdf (se estiver instalado)
    secao("6. O PYPDF — se instalado")
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        escrever(f"Páginas: {len(reader.pages)}")
        page = reader.pages[0]
        texto = page.extract_text() or ""
        escrever("Texto (primeiros 500 chars):")
        escrever(texto[:500])
        escrever("")
        especiais = [c for c in texto if ord(c) > 127]
        escrever(f"Caracteres especiais (ord > 127): {len(especiais)}")
        for c in especiais[:20]:
            escrever(f"  {c!r} (ord={ord(c)}, hex={hex(ord(c))})")
        # Ver as fontes
        try:
            fonts = page.get("/Resources", {}).get("/Font", {})
            escrever(f"Fontes: {fonts}")
        except Exception:
            pass
    except ImportError:
        escrever("pypdf não instalado (pular)")
    except Exception as e:
        escrever(f"ERRO (pypdf): {e}")

    # 7. Ver o ToUnicode CMap (o pdfminer)
    secao("7. O ToUnicode CMap (pdfminer)")
    try:
        from pdfminer.high_level import extract_pages
        from pdfminer.layout import LTChar
        from pdfminer.pdffont import PDFFont

        # Ver as fontes e o ToUnicode (o pdfminer)
        for page_layout in extract_pages(io.BytesIO(pdf_bytes)):
            for element in page_layout:
                if isinstance(element, LTChar):
                    escrever(f"Char: {element.get_text()!r} | font={element.fontname}")
                    break
            break

        # Ver o ToUnicode (o pdfminer — o PDFFont)
        from pdfminer.pdfdocument import PDFDocument
        from pdfminer.pdfparser import PDFParser
        from pdfminer.pdfpage import PDFPage
        from pdfminer.pdfinterp import PDFResourceManager, PDFPageInterpreter
        from pdfminer.converter import PDFPageAggregator

        # (o ToUnicode — o pdfminer — não é trivial de aceder; ver o fontname)
        escrever("(o ToUnicode CMap — a ver no pdfplumber)")
    except ImportError:
        escrever("pdfminer não instalado (pular)")
    except Exception as e:
        escrever(f"ERRO (pdfminer): {e}")

    # 8. O pdfplumber — o ToUnicode
    secao("8. O ToUnicode (pdfplumber — page.chars[].attrib)")
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            page = pdf.pages[0]
            for char in page.chars[:5]:
                escrever(f"Char: {char['text']!r}")
                escrever(f"  fontname: {char['fontname']}")
                escrever(f"  attrib: {char.get('attrib', {})}")
                escrever(f"  matrix: {char.get('matrix')}")
                escrever(f"  bbox: {char.get('bbox')}")
                escrever("")
    except Exception as e:
        escrever(f"ERRO (pdfplumber): {e}")

    # 9. Comparar os 3 extratores (os caracteres)
    secao("9. COMPARAR OS 3 EXTRATORES")
    textos = {}
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            textos["pdfplumber"] = (pdf.pages[0].extract_text() or "")[:500]
    except Exception:
        pass
    try:
        import fitz
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        textos["pymupdf"] = doc[0].get_text()[:500]
        doc.close()
    except Exception:
        pass
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        textos["pypdf"] = (reader.pages[0].extract_text() or "")[:500]
    except Exception:
        pass

    for nome, texto in textos.items():
        escrever(f"--- {nome} ---")
        escrever(texto)
        escrever("")

    escrever("=" * 80)
    escrever("FIM")
    escrever("=" * 80)

    print("Estudo concluído. Ver estudo_pdf.txt")


if __name__ == "__main__":
    main()
