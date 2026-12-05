"""The nine equations as PNG images in matplotlib mathtext, font STIX.

Used when the OMML version does not match the LaTeX render (see REPORT.md).
Each numbered row of the ``align`` blocks in
``paper/tex/sections/03_data_protocol.tex`` is translated to mathtext syntax,
rendered at 10 pt with ``mathtext.fontset = "stix"`` (a Times-compatible
font), and saved at 600 dpi. The number "(n)" is not part of the image.
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

from latex_to_omml import equation_rows  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "paper" / "aip" / "equations"
FONT_PT = 10
DPI = 600


def to_mathtext(row: str) -> str:
    """LaTeX row to mathtext. Only spelling changes, no change of symbols."""
    s = re.sub(r"\s+", " ", row).strip()
    s = re.sub(r"\\text\{([^}]*)\}",
               lambda m: "\\mathrm{" + m.group(1).replace(" ", "\\,") + "}",
               s)
    s = s.replace("\\operatorname{logit}", "\\mathrm{logit}")
    s = s.replace("\\Pr", "\\mathrm{Pr}")
    s = s.replace("\\bigl", "\\left").replace("\\bigr", "\\right")
    s = s.replace("\\mid", "|")
    s = re.sub(r"\\frac(?![a-zA-Z])", r"\\dfrac", s)
    s = re.sub(r"\\ge(?![a-zA-Z])", r"\\geq", s)
    s = re.sub(r"\\le(?![a-zA-Z])", r"\\leq", s)
    s = s.replace("\\qquad", "\\quad")  # keeps wide rows inside 16 cm
    return s


def render(row: str, path: Path) -> Path:
    """Write one equation to path (PNG), returns the path."""
    fig = plt.figure(figsize=(8, 1))
    fig.patch.set_facecolor("white")
    text = "$" + to_mathtext(row) + "$"
    fig.text(0.01, 0.5, text, fontsize=FONT_PT, va="center", ha="left")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.01,
                facecolor="white")
    plt.close(fig)
    return path


def equation_pngs() -> list[Path]:
    """Nine PNGs, in paper order, rendered at 10 pt with STIX fonts."""
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["font.family"] = "STIXGeneral"
    out = []
    for n, row in enumerate(equation_rows(), 1):
        out.append(render(row, OUT_DIR / f"stix{n:02d}.png"))
    return out


if __name__ == "__main__":
    for p in equation_pngs():
        print(p.name)
