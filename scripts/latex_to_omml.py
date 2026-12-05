"""Nine display equations of paper/tex as Word-native OMML, via pandoc.

Each numbered row of the ``align`` blocks in
``paper/tex/sections/03_data_protocol.tex`` is written to its own small
LaTeX file, converted with ``pandoc -f latex -t docx``, and the ``m:oMath``
element is taken from the resulting ``word/document.xml``. The equation
numbers "(1)" to "(9)" are not part of these objects; the build puts them in
text after a tab.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "paper" / "tex" / "sections" / "03_data_protocol.tex"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def align_rows(src: str) -> list[str]:
    """Rows of every align block, labels and alignment marks removed."""
    rows: list[str] = []
    for body in re.findall(r"\\begin\{align\}(.*?)\\end\{align\}", src,
                           re.S):
        for row in body.split("\\\\"):
            row = re.sub(r"\\label\{[^}]*\}", "", row).strip()
            if not row:
                continue
            row = row.rstrip(",").strip()
            row = row.replace("&&", "\\qquad").replace("&", "")
            rows.append(row.strip())
    return rows


def equation_rows() -> list[str]:
    rows = align_rows(SOURCE.read_text(encoding="utf-8"))
    if len(rows) != 9:
        raise ValueError(f"expected 9 equation rows, found {len(rows)}")
    return rows


def pandoc_omml(latex: str, tmp: Path) -> etree._Element:
    """One equation through pandoc; returns its m:oMath element."""
    src = tmp / "eq.tex"
    out = tmp / "eq.docx"
    src.write_text("\\[\n" + latex + "\n\\]\n", encoding="utf-8")
    subprocess.run(["pandoc", "-f", "latex", "-t", "docx", str(src),
                    "-o", str(out)], check=True, capture_output=True)
    with zipfile.ZipFile(out) as z:
        root = etree.fromstring(z.read("word/document.xml"))
    found = root.findall(f".//{{{M_NS}}}oMath")
    if len(found) != 1:
        raise ValueError(f"pandoc gave {len(found)} oMath for: {latex}")
    return found[0]


def set_times_10pt(omath: etree._Element) -> None:
    """Every run in the equation: Times New Roman, 10 pt (sz 20)."""
    for r in omath.iter(f"{{{M_NS}}}r"):
        old = r.find(f"{{{W_NS}}}rPr")
        if old is not None:
            r.remove(old)
        rpr = etree.Element(f"{{{W_NS}}}rPr")
        fonts = etree.SubElement(rpr, f"{{{W_NS}}}rFonts")
        for attr in ("ascii", "hAnsi", "cs"):
            fonts.set(f"{{{W_NS}}}{attr}", "Times New Roman")
        for tag in ("sz", "szCs"):
            etree.SubElement(rpr, f"{{{W_NS}}}{tag}").set(
                f"{{{W_NS}}}val", "20")
        mpr = r.find(f"{{{M_NS}}}rPr")
        if mpr is not None:
            mpr.addnext(rpr)
        else:
            r.insert(0, rpr)


def omml_equations() -> list[str]:
    """Nine m:oMath XML strings, in paper order, Times New Roman 10 pt."""
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for row in equation_rows():
            el = pandoc_omml(row, Path(tmp))
            set_times_10pt(el)
            out.append(etree.tostring(el, encoding="unicode"))
    return out


if __name__ == "__main__":
    for n, xml in enumerate(omml_equations(), 1):
        print(n, len(xml))
