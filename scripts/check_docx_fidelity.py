"""Check that paper/aip/main.docx carries the text of the LaTeX PDF.

Six checks, each printed as PASS or FAIL with counts:
  URL        every URL in the PDF appears in the DOCX
  DOI        every DOI in the PDF appears in the DOCX
  number     every decimal (\\d+\\.\\d+) in the PDF body appears in the DOCX
  cross-ref  every "Section N" in the DOCX names a numbered DOCX heading
  table      every DOCX table cell appears in the PDF; table numbers match
  figure     every DOCX figure caption appears in the PDF; figure numbers match

Declared exemptions, the only places where content is skipped or relaxed:
  1. Abstract. The DOCX abstract comes from paper/aip/abstract_aip.tex, a
     separate file kept under the 300-word limit, and it has no URL. The PDF
     text before the Introduction heading is skipped for the URL, DOI and
     number checks.
  2. arXiv URLs. APA 7 prints the DOI in place of the arXiv URL, so the PDF
     URL https://arxiv.org/abs/<id> counts as present when the DOCX holds
     10.48550/ARXIV.<id>.
  3. Heading numbers. The PDF prints LaTeX heading numbers, which differ from
     the DOCX numbers (Related work is folded into the Introduction), and the
     DOCX numbers come from Word numbering. A decimal that starts a PDF heading
     line is not checked.
  4. E3 thresholds. The E3 formula is an image, so the threshold values 0.10,
     0.11 and 0.20 of {0.10, 0.11, ..., 0.20} are not DOCX text.
  5. Typography. Curly and straight quotes count as equal. Numbers printed
     inside figure images are not in the PDF text and are not checked.

Usage: python scripts/check_docx_fidelity.py --pdf PDF --docx DOCX
Exit status 1 when any check fails.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

E3_THRESHOLDS = {"0.10", "0.11", "0.20"}
ARXIV_RE = re.compile(r"arxiv\.org/abs/([0-9.]+)", re.IGNORECASE)
DECIMAL_RE = re.compile(r"(?<![\d.])\d+\.\d+(?!\.?\d)")
URL_RE = re.compile(r"https?://\S+")
DOI_RE = re.compile(r"10\.\d{4,9}/\S+")
SECTION_RE = re.compile(r"Sections?\s+(\d+(?:\.\d+)*)")
HEADING_LINE_RE = re.compile(r"^(\d+(?:\.\d+)*)\s+[A-Z][^\n]{0,80}$", re.M)
QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'",
                        "\u201c": '"', "\u201d": '"'})


def norm(s: str) -> str:
    """NFKC, straight quotes, NBSP as space."""
    s = unicodedata.normalize("NFKC", s).translate(QUOTES)
    return s.replace("\xa0", " ")


def strip_trailing(s: str) -> str:
    """Drop sentence punctuation; drop ')' and ']' only when unbalanced."""
    s = s.rstrip(".,;:")
    pairs = {")": "(", "]": "["}
    while s and s[-1] in pairs and s.count(s[-1]) > s.count(pairs[s[-1]]):
        s = s[:-1].rstrip(".,;:")
    return s


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def pdf_text(pdf: Path) -> str:
    out = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True,
                         text=True, check=True).stdout
    return norm(out)


def docx_parts(docx: Path) -> tuple[list[str], list[list[str]]]:
    """Paragraph texts in body order, and the cell texts of each table."""
    doc = Document(str(docx))
    paras = [norm(p.text) for p in doc.paragraphs]
    tables = [[norm(c.text) for row in t.rows for c in row.cells]
              for t in doc.tables]
    return paras, tables


def docx_headings(docx: Path) -> set[str]:
    """Numbers of the numbered headings, computed from the heading levels.
    Word numbers the headings, so the number is not in the paragraph text."""
    doc = Document(str(docx))
    counters = [0, 0, 0]
    numbers: set[str] = set()
    for p in doc.paragraphs:
        name = p.style.name
        if not name.startswith("Heading "):
            continue
        level = int(name.split()[1])
        if level not in (1, 2, 3):
            continue
        ppr = p._p.pPr
        num = ppr.find(qn("w:numPr")) if ppr is not None else None
        if num is not None and num.find(qn("w:numId")).get(qn("w:val")) == "0":
            continue
        counters[level - 1] += 1
        for i in range(level, 3):
            counters[i] = 0
        numbers.add(".".join(str(c) for c in counters[:level]))
    return numbers


def pdf_body(text: str) -> str:
    """PDF text from the Introduction heading on (the abstract is exempt)."""
    m = re.search(r"^\s*1\s+Introduction\s*$", text, re.MULTILINE)
    return text[m.start():] if m else text


# ---------------------------------------------------------------------------
# Links in the PDF text. pdftotext breaks lines inside URLs and DOIs, so the
# tokens of each line are rejoined here.
# ---------------------------------------------------------------------------

def pdf_links(text: str):
    """Return (urls, doi_candidates, masked_text).

    urls: set of URLs, with line breaks repaired.
    doi_candidates: list of (as printed, rejoined) pairs; the rejoined form
        is None when the DOI does not break across lines.
    masked_text: the text with every URL and DOI token removed, for the
        decimal check.
    """
    lines = text.replace("-\n", "-").split("\n")
    tokens: list[tuple[str, bool]] = []
    for line in lines:
        words = line.split()
        for i, w in enumerate(words):
            tokens.append((w, i == len(words) - 1))
    urls: set[str] = set()
    dois: list[tuple[str, str | None]] = []
    masked: list[str] = []
    i = 0
    while i < len(tokens):
        w, line_end = tokens[i]
        if w.startswith("http"):
            while line_end and i + 1 < len(tokens):
                host_only = "/" not in w.split("://", 1)[-1]
                incomplete = w.endswith(("-", "/")) or (
                    w.endswith(".") and host_only)
                if not incomplete:
                    break
                i += 1
                w += tokens[i][0]
                line_end = tokens[i][1]
            urls.add(strip_trailing(w))
            i += 1
            continue
        if w.startswith("10.") and "/" in w:
            plain = strip_trailing(w)
            joined = None
            j = i
            cur, end = w, line_end
            while (end and j + 1 < len(tokens)
                   and tokens[j + 1][0][:1].isdigit()):
                j += 1
                cur += tokens[j][0]
                end = tokens[j][1]
                joined = strip_trailing(cur)
            dois.append((plain, joined))
            i = j + 1
            continue
        masked.append(w)
        i += 1
    return urls, dois, " ".join(masked)


def docx_urls(text: str) -> set[str]:
    return {strip_trailing(u) for u in URL_RE.findall(text)}


def docx_dois(text: str) -> set[str]:
    return {strip_trailing(d) for d in DOI_RE.findall(text)}


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def check(pdf: Path, docx: Path) -> list[tuple[str, bool, str]]:
    ptext = pdf_text(pdf)
    body = pdf_body(ptext)
    paras, tables = docx_parts(docx)
    dtext = "\n".join(paras)
    dall = dtext + "\n" + "\n".join(c for t in tables for c in t)
    headings = docx_headings(docx)
    results: list[tuple[str, bool, str]] = []

    # 1 URL
    purls, pdois, masked = pdf_links(body)
    durls = docx_urls(dall)
    missing_url, covered_by_doi = [], 0
    for u in sorted(purls):
        if u in durls:
            continue
        m = ARXIV_RE.search(u)
        if m and ("10.48550/arxiv." + m.group(1)).lower() in dall.lower():
            covered_by_doi += 1
            continue
        missing_url.append(u)
    results.append(("URL", not missing_url,
                    f"{len(purls)} distinct PDF URLs outside the abstract; "
                    f"{len(purls) - len(missing_url) - covered_by_doi} "
                    "in DOCX, "
                    f"{covered_by_doi} as arXiv DOI; missing: {missing_url}"))

    # 2 DOI
    ddoi = docx_dois(dall)
    missing_doi = []
    for plain, joined in pdois:
        if plain in ddoi or (joined is not None and joined in ddoi):
            continue
        missing_doi.append(joined or plain)
    results.append(("DOI", not missing_doi,
                    f"{len(pdois)} PDF DOI mentions outside the abstract; "
                    f"{len(pdois) - len(missing_doi)} in DOCX; "
                    f"missing: {missing_doi}"))

    # 3 decimals
    pnum = set(DECIMAL_RE.findall(masked))
    dnum = set(DECIMAL_RE.findall(
        " ".join(URL_RE.sub(" ", DOI_RE.sub(" ", dall)).split())))
    pdf_heads = set(HEADING_LINE_RE.findall(body))
    exempt = pdf_heads | E3_THRESHOLDS
    skipped = sorted((pnum & exempt) - dnum)
    missing_num = sorted(pnum - dnum - exempt)
    results.append(("number", not missing_num,
                    f"{len(pnum)} decimals in PDF body; exempt "
                    f"{skipped}; missing in DOCX: {missing_num}"))

    # 4 cross-references
    refs = set(SECTION_RE.findall(dall))
    bad_refs = sorted(r for r in refs if r not in headings)
    results.append(("cross-ref", not bad_refs,
                    f"{len(refs)} 'Section N' references in DOCX; "
                    f"{len(headings)} numbered headings; "
                    f"not numbered: {bad_refs}"))

    # 5 tables
    ptight = re.sub(r"\s+", "", ptext)
    cells = [re.sub(r"\s+", "", c) for t in tables for c in t]
    cells = [c for c in cells if c]
    miss_cells = [c for c in cells if c not in ptight]
    cap_pdf = set(re.findall(r"Table (\d+):", ptext))
    cap_docx = set(re.findall(r"Table (\d+):", dtext))
    ok_tab = (not miss_cells and cap_pdf == cap_docx
              and len(tables) == len(cap_docx))
    results.append(("table", ok_tab,
                    f"{len(tables)} DOCX tables, {len(cells)} non-empty "
                    "cells; "
                    f"cells missing in PDF: {len(miss_cells)} "
                    f"{miss_cells[:3]}; table numbers PDF {sorted(cap_pdf)}, "
                    f"DOCX {sorted(cap_docx)}"))

    # 6 figures
    fig_docx = [p for p in paras if re.match(r"Figure \d+:", p)]
    fig_pdf = re.findall(r"Figure \d+:[^\n]*", ptext)
    ptight_full = re.sub(r"\s+", "", ptext)
    miss_fig = [cap[:30] for cap in fig_docx
                if re.sub(r"\s+", "", cap)[:60] not in ptight_full]
    nums_pdf = {re.match(r"Figure (\d+):", f).group(1) for f in fig_pdf}
    nums_docx = {re.match(r"Figure (\d+):", f).group(1) for f in fig_docx}
    ok_fig = not miss_fig and nums_pdf == nums_docx
    results.append(("figure", ok_fig,
                    f"{len(fig_docx)} DOCX captions; figure numbers PDF "
                    f"{sorted(nums_pdf)}, DOCX {sorted(nums_docx)}; "
                    f"captions missing in PDF: {miss_fig}"))
    return results


def report(results) -> bool:
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    return all(ok for _, ok, _ in results)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pdf", type=Path,
                    default=root / "paper" / "tex" / "main.pdf")
    ap.add_argument("--docx", type=Path,
                    default=root / "paper" / "aip" / "main.docx")
    args = ap.parse_args()
    if not report(check(args.pdf, args.docx)):
        sys.exit(1)


if __name__ == "__main__":
    main()
