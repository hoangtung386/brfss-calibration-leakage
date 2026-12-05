"""Build the Acta Informatica Pragensia (AIP) submission as DOCX.

paper/tex is the source of the text. This script reads paper/tex/main.tex,
paper/tex/sections/*.tex, paper/tex/refs.bib and two AIP-only sources
(paper/aip/abstract_aip.tex, paper/aip/declarations.tex), takes the tables
from results/ through scripts/docx_tables.py, and writes paper/aip/main.docx
on top of the journal template paper/aip/template.docx.

Every difference between the LaTeX paper and the DOCX is made here, never
by hand in the DOCX: section moves and renames (STRUCTURE_MAP), APA author-
year citations, keyword capitalisation, caption prefixes. The converter
accepts only the LaTeX macros listed in INLINE_MACROS and MATH_MACROS and
raises on any other macro.

After writing the DOCX the script reopens it and runs the checks of
paper/aip/REPORT.md. Any failed check raises. With --render it also
converts the DOCX to PDF with LibreOffice and renders every page.

Usage:
  .venv/bin/python scripts/make_docx.py [--render] [--refresh-crossref]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import docx
import latex2mathml.converter
import mathml2omml
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt
from lxml import etree

import check_docx_fidelity
import docx_tables
import latex_to_omml
import mathtext_equations

# Headings keep their numbers ("1 Introduction", "3.2 ..."), as in the
# LaTeX paper, because the text has 24 \ref to sections. Set to False to
# drop the numbers; section references then print the section title.
NUMBER_HEADINGS = True

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "paper" / "tex"
AIP = ROOT / "paper" / "aip"
TEMPLATE = AIP / "template.docx"
OUT_DOCX = AIP / "main.docx"
EQ_DIR = AIP / "equations"
PAGES_DIR = AIP / "pages"
CROSSREF_CACHE = AIP / "crossref_cache.json"
CITATION_MAP = AIP / "citation_map.csv"
REPORT = AIP / "REPORT.md"

SERIF = "Times New Roman"
TEXT_WIDTH_CM = 16.0  # A4 210 mm minus two 2.5 cm margins
MINUS = "\u2212"
NBSP = "\u00a0"

AUTHOR = "Tung H. V. Le"
EMAIL = "Tung.LVH251239E@sis.hust.edu.vn"
AFFILIATION = (
    "Faculty of Information Technology, Hanoi University of Science and "
    "Technology, No. 1 Dai Co Viet, Hai Ba Trung, Hanoi 100000, Vietnam; "
    + EMAIL
)

# Build-made differences from the LaTeX paper. Listed in REPORT.md.
STRUCTURE_MAP = [
    ("02_related_work.tex", "\\section{Related work}",
     "Heading 2 \"Literature review\" at the end of Introduction"),
    ("03_data_protocol.tex", "\\section{Data and protocol}",
     "Heading 1 \"Methods\""),
    ("06_limitations.tex", "\\section{Limitations}",
     "Heading 2 \"Limitations\" at the end of Discussion"),
    ("07_conclusion.tex", "\\section*{Data availability}",
     "Item \"Data Availability\" under Additional Information and "
     "Declarations; removed from the end of the paper"),
    ("00_abstract.tex", "abstract environment",
     "Replaced by paper/aip/abstract_aip.tex (structured abstract)"),
    ("00_abstract.tex", "Keywords line",
     "Each keyword capitalised, list ends with a full stop"),
    ("all sections", "\\citep, \\citet (numbered, unsrtnat)",
     "APA 7 author-year: (Name, year) / Name (year)"),
    ("all sections", "\\ref to a section",
     "DOCX section number (see label table)"),
    ("tables/*.tex", "\\caption{...}",
     "\"Table N: <caption> Source: Authors.\" above the table"),
    ("04_results.tex", "figure \\caption{...}",
     "\"Figure N: <caption> Source: Authors.\" below the figure"),
    ("03_data_protocol.tex", "algorithm \\caption{...}",
     "\"Algorithm N: <caption>\" above the code"),
    ("04_results.tex", "\\begin{figure} leakage_audit.png (Figure 1)",
     "DOCX only: placed above Table 1, not below it; at 12.5 cm it did not "
     "fit on page 6 below the table"),
    ("04_results.tex", "\\includegraphics[width=f\\linewidth]",
     "Width f x 16 cm; DOCX only: Figure 2 (calibration_states.png) at "
     "13 cm, Figure 5 (subgroup_slopes.png) at 16 cm (see FIGURE_WIDTH_CM)"),
    ("03_data_protocol.tex", "equations (9 rows)",
     "DOCX: mathtext STIX PNGs at 10 pt in tab-based paragraphs; OMML "
     "rejected (see Equations in this file)"),
    ("04_results.tex", "decision_curve.png (Figure 3)",
     "DOCX and LaTeX: replotted by scripts/replot_decision_curve.py, y axis "
     "-0.05 to 0.15 (the -0.05 to 0.03 range of the request would hide "
     "the model curves)"),
    ("03_data_protocol.tex", "align environments",
     "One PNG (600 dpi, Latin Modern) per numbered equation in a 2x1 "
     "table"),
]

# Figure widths follow the LaTeX \linewidth fractions (of 16 cm), except
# the wide three-panel Figure 2, whose labels are too small at 0.65.
FIGURE_WIDTH_CM = {"calibration_states.png": 11.0,
                   "leakage_audit.png": 12.5,
                   "reliability.png": 7.5,
                   "subgroup_slopes.png": 16.0}

TITLE_MAP = {"Related work": "Literature review", "Data and protocol":
             "Methods"}


class ConvertError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# Bibliography: parse refs.bib, fill missing fields from Crossref, APA 7.
# ---------------------------------------------------------------------------

def _brace_end(s: str, i: int) -> int:
    """Index just past the brace group that opens at s[i] == '{'."""
    assert s[i] == "{", (s[i:i + 20])
    depth = 0
    for k in range(i, len(s)):
        if s[k] == "{":
            depth += 1
        elif s[k] == "}":
            depth -= 1
            if depth == 0:
                return k + 1
    raise ConvertError(f"unbalanced braces near: {s[i:i + 40]!r}")


def parse_bib(text: str) -> dict[str, dict[str, str]]:
    entries: dict[str, dict[str, str]] = {}
    head = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,")
    pos = 0
    while m := head.search(text, pos):
        start = m.end() - len(m.group(0)) + m.group(0).index("{")
        end = _brace_end(text, start)
        body = text[m.end():end - 1]
        fields = {"type": m.group(1).lower()}
        i = 0
        fre = re.compile(r"\s*,?\s*(\w+)\s*=\s*")
        while i < len(body):
            fm = fre.match(body, i)
            if not fm:
                break
            name = fm.group(1).lower()
            i = fm.end()
            if body[i] == "{":
                j = _brace_end(body, i)
                value = body[i + 1:j - 1]
            else:
                j = i
                while j < len(body) and body[j] not in ",}":
                    j += 1
                value = body[i:j]
            fields[name] = re.sub(r"\s+", " ", value).strip()
            i = j
        entries[m.group(2)] = fields
        pos = end
    return entries


def unbrace(s: str) -> str:
    return s.replace("{", "").replace("}", "")


def norm_title(s: str) -> str:
    s = unicodedata.normalize("NFKD", unbrace(s)).lower()
    return re.sub(r"[^a-z0-9]+", "", s)


def _crossref_get(url: str) -> dict | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "brfss-calibration-leakage/0.2 (mailto:"
            + EMAIL + ")"
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as fh:
            return json.load(fh)["message"]
    except Exception as exc:  # noqa: BLE001 - record and continue
        return {"_error": str(exc)}


def _trim(msg: dict) -> dict:
    keep = ["DOI", "title", "subtitle", "volume", "issue", "page",
            "article-number", "issued", "type", "container-title", "author"]
    return {k: msg[k] for k in keep if k in msg}


def crossref_records(bib: dict, refresh: bool) -> dict:
    cache = {}
    if CROSSREF_CACHE.exists() and not refresh:
        cache = json.loads(CROSSREF_CACHE.read_text(encoding="utf-8"))
    changed = False
    for key, e in sorted(bib.items()):
        if key in cache:
            continue
        changed = True
        if "doi" in e:
            msg = _crossref_get(
                "https://api.crossref.org/works/"
                + urllib.parse.quote(e["doi"], safe="/")
            )
            cache[key] = {"how": "doi", "record": _trim(msg or {}),
                          "error": (msg or {}).get("_error")}
        else:
            first = e.get("author", "").split(" and ")[0].split(",")[0]
            y = e.get("year", "")
            q = urllib.parse.urlencode(
                {"query.bibliographic": unbrace(e["title"]),
                 "query.author": unbrace(first),
                 "filter": f"from-pub-date:{y},until-pub-date:{y}",
                 "rows": 3}
            )
            msg = _crossref_get("https://api.crossref.org/works?" + q)
            items = (msg or {}).get("items", [])
            cache[key] = {"how": "search",
                          "candidates": [_trim(x) for x in items],
                          "error": (msg or {}).get("_error")}
    if changed:
        CROSSREF_CACHE.write_text(
            json.dumps(cache, indent=1, ensure_ascii=False, sort_keys=True)
            + "\n",
            encoding="utf-8",
        )
    return cache


def _cr_year(rec: dict) -> str:
    try:
        return str(rec["issued"]["date-parts"][0][0])
    except (KeyError, IndexError, TypeError):
        return ""


def fill_from_crossref(bib: dict, cache: dict) -> dict[str, list[str]]:
    """Fill only missing volume/number/pages/doi. Never author or year."""
    log: dict[str, list[str]] = {}
    for key, e in bib.items():
        log[key] = []
        entry = cache.get(key, {})
        rec = None
        if entry.get("how") == "doi":
            rec = entry.get("record") or None
            if not rec or "DOI" not in rec:
                log[key].append("Crossref: no record for this DOI "
                                "(DataCite or not registered)")
                rec = None
        else:
            # Accept a search hit only if year, first author and journal
            # agree and the title is the same (Crossref may store the part
            # after the colon as a separate subtitle, or drop it).
            want = unbrace(e["title"])
            first = norm_title(split_names(e["author"])[0][0])
            for cand in entry.get("candidates", []):
                t = (cand.get("title") or [""])[0]
                sub = (cand.get("subtitle") or [""])[0]
                same_title = (
                    norm_title(want) in {norm_title(t),
                                         norm_title(t + ": " + sub)}
                    or (":" in want and norm_title(want.split(":")[0])
                        == norm_title(t))
                )
                authors = cand.get("author") or [{}]
                same_author = norm_title(authors[0].get("family", "")) \
                    == first
                journal = e.get("journal") or e.get("booktitle", "")
                cont = (cand.get("container-title") or [""])[0]
                same_venue = norm_title(journal) == norm_title(cont)
                if (same_title and same_author and same_venue
                        and _cr_year(cand) == e.get("year")):
                    rec = cand
                    break
            if rec is None:
                log[key].append("Crossref search: no record with the same "
                                "title, first author, venue and year; "
                                "nothing filled")
                continue
            e["doi"] = rec["DOI"]
            log[key].append(f"doi={rec['DOI']} (Crossref search: title, "
                            "first author, journal and year match)")
        if rec is None:
            continue
        for bib_name, cr_name in (("volume", "volume"), ("number", "issue")):
            val = str(rec.get(cr_name, "")).strip()
            if bib_name not in e and val and val != "0":
                e[bib_name] = val
                log[key].append(f"{bib_name}={val}")
        if "pages" not in e:
            page = str(rec.get("page", "")).strip()
            art = str(rec.get("article-number", "")).strip()
            if page and ("-" in page or page == art):
                e["pages"] = page
                log[key].append(f"pages={page}")
            elif art:
                e["article_number"] = art
                log[key].append(f"article number={art}")
            elif page:
                log[key].append(f"Crossref page '{page}' is not a page "
                                "range or article number; not used")
    return log


SUFFIXES = {"Jr", "Jr.", "Sr", "Sr.", "II", "III"}


def split_names(field_value: str) -> list[tuple[str, str, str]]:
    out = []
    for name in unbrace(field_value).split(" and "):
        last, first = (x.strip() for x in name.split(",", 1))
        suffix = ""
        parts = last.split()
        if parts[-1] in SUFFIXES:
            suffix = parts[-1].rstrip(".") + "."
            last = " ".join(parts[:-1])
        out.append((last, first, suffix))
    return out


def initials(first: str) -> str:
    out = []
    for tok in first.split():
        if "-" in tok:
            out.append("-".join(p[0] + "." for p in tok.split("-") if p))
            continue
        t = tok.rstrip(".")
        if len(t) > 1 and t.isupper():
            out.extend(c + "." for c in t)
        else:
            out.append(t[0] + ".")
    return " ".join(out)


def apa_author_list(names) -> str:
    parts = [
        f"{last}, {initials(first)}" + (f", {suf}" if suf else "")
        for last, first, suf in names
    ]
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + ", & " + parts[-1]


def fold(s: str) -> str:
    """Lower-case, accents removed: the form used for alphabetising."""
    s = unicodedata.normalize("NFKD", unbrace(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def apa_key(e: dict) -> tuple:
    """APA 7 section 9.47 order: surname of author 1, then author 2, and
    so on, then year, then title. A work without an author is sorted by
    its title."""
    if "author" in e:
        names = tuple(fold(last) for last, _, _ in split_names(e["author"]))
    else:
        names = (fold(e["title"]),)
    return (names, e.get("year", ""), norm_title(e["title"]))


# Sentence case for article titles (APA 7 section 9.22). Only the case of
# the words changes; the check in build() rejects any other edit. Words
# listed in PROTECTED keep their form.
SENTENCE_CASE = {
    "Efron1997": "Improvements on cross-validation: The 632+ bootstrap method",
    "Hand2006": "Classifier technology and the illusion of progress",
    "HebertJohnson2017": "Multicalibration: Calibration for the "
                         "(computationally-identifiable) masses",
    "Kapoor2022": "Leakage and the reproducibility crisis in ML-based science",
    "Nixon2019": "Measuring calibration in deep learning",
    "Xie2019": "Building risk prediction models for type 2 diabetes using "
               "machine learning techniques",
    "Zhang2025": "A comparative study of logistic regression and machine "
                 "learning models for diabetes prediction using the BRFSS "
                 "dataset",
}
# Not changed because the case of a dataset name is unclear: UCI2017 keeps
# "CDC Diabetes Health Indicators" and is marked "?" in REPORT.md.
UNSURE_TITLE = {"UCI2017"}
PROTECTED = ("BRFSS", "CDC", "UCI", "AUROC", "AUPRC", "ECE", "GECE", "ORDCAL",
             "ML", "AI", "LLM", "SHAP", "SMOTE", "LightGBM", "XGBoost",
             "CatBoost", "Python", "U.S.")


def ref_title(key: str, raw: str) -> str:
    new = SENTENCE_CASE.get(key)
    if new is None:
        return unbrace(raw)
    old = unbrace(raw)
    alnum = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())  # noqa: E731
    if alnum(new) != alnum(old):
        raise ConvertError(f"sentence case of {key} changes words, not case")
    for tok in PROTECTED:
        if tok in old and tok not in new:
            raise ConvertError(f"sentence case of {key} lost {tok}")
    return new


@dataclass
class Ref:
    key: str
    entry: dict
    paren: list = field(default_factory=list)  # runs "(...)" content
    narrative: list = field(default_factory=list)
    full: list = field(default_factory=list)  # runs (text, italic, url)

    def sort_key(self):
        return apa_key(self.entry)

    @staticmethod
    def text(runs) -> str:
        return "".join(r[0] for r in runs)


def build_ref(key: str, e: dict) -> Ref:
    year = e["year"]
    title = ref_title(key, e["title"])
    ref = Ref(key, e)
    if "author" in e:
        names = split_names(e["author"])
        lasts = [n[0] for n in names]
        if len(lasts) == 1:
            p, n = lasts[0], lasts[0]
        elif len(lasts) == 2:
            p = f"{lasts[0]} & {lasts[1]}"
            n = f"{lasts[0]} and {lasts[1]}"
        else:
            p = n = f"{lasts[0]} et al."
        ref.paren = [(f"{p}, {year}", False)]
        ref.narrative = [(f"{n} ({year})", False)]
        lead = [(apa_author_list(names) + f" ({year}). ", False)]
    else:
        # APA 7: a work with no author moves its title to the author
        # position; a data set title is italic, also in the citation.
        ref.paren = [(title, True), (f", {year}", False)]
        ref.narrative = [(title, True), (f" ({year})", False)]
        lead = []
    pages = e.get("pages", "").replace("--", "\u2013")
    runs: list = list(lead)
    end = "" if title.endswith(("?", "!")) else "."
    typ = e["type"]
    if typ == "article":
        runs.append((f"{title}{end} ", False))
        runs.append((unbrace(e["journal"]), True))
        if "volume" in e:
            runs.append((", ", False))
            runs.append((e["volume"], True))
            if "number" in e:
                runs.append((f"({e['number']})", False))
        if pages:
            runs.append((f", {pages}", False))
        elif "article_number" in e:
            runs.append((f", Article {e['article_number']}", False))
        runs.append((".", False))
        if "online first" in e.get("note", "").lower():
            runs.append((" Advance online publication.", False))
    elif typ == "inproceedings":
        runs.append((f"{title}{end} In ", False))
        runs.append((unbrace(e["booktitle"]), True))
        inner = []
        if "volume" in e:
            inner.append(f"Vol. {e['volume']}")
        if pages:
            inner.append(f"pp. {pages}")
        if inner:
            runs.append((" (" + ", ".join(inner) + ")", False))
        pub = e.get("publisher") or e.get("organization")
        runs.append((f". {unbrace(pub)}." if pub else ".", False))
    elif typ == "misc" and "author" in e:
        # arXiv preprint (APA 10.3): the title is roman; only a journal or
        # proceedings name is italic.
        runs.append((title, False))
        runs.append((f"{end} {unbrace(e['publisher'])}.", False))
    elif typ == "misc":
        runs.append((title, True))
        runs.append((f" [Data set]. ({year}). {unbrace(e['publisher'])}.",
                     False))
    else:
        raise ConvertError(f"no APA rule for entry type {typ} ({key})")
    if "doi" in e:
        url = "https://doi.org/" + e["doi"]
        runs.append((" ", False))
        runs.append((url, False, url))
    ref.full = runs
    return ref


# ---------------------------------------------------------------------------
# LaTeX reading
# ---------------------------------------------------------------------------

INLINE_MACROS = {"textbf", "emph", "texttt", "url", "citep", "citet", "ref",
                 "eqref", "label"}
INLINE_ESCAPES = {"%": "%", "_": "_", "&": "&"}

MATH_SYMBOLS = {
    "lambda": "\u03bb", "times": "\u00d7", "ge": "\u2265", "geq": "\u2265",
    "le": "\u2264", "leq": "\u2264", "gets": "\u2190", "in": "\u2208",
    "infty": "\u221e", "ell": "\u2113", "pi": "\u03c0", "ldots": "\u2026",
    "approx": "\u2248", "cdot": "\u00b7", "delta": "\u03b4", "mid": "|",
}
MATH_FUNCS = {"max", "min", "arg", "Pr"}
MATH_TEXT = {"mathrm", "text", "operatorname"}
MATH_ACCENTS = {"hat": "\u0302", "bar": "\u0304"}
MATH_MACROS = (set(MATH_SYMBOLS) | MATH_FUNCS | MATH_TEXT
               | set(MATH_ACCENTS) | {"mathcal", "qquad", "{", "}"})
MATH_OPS = {"=", "\u2265", "\u2264", "\u2190", "\u2208", "\u2248", "\u00d7",
            "<", ">", "+", MINUS, "\u00b7", "|", ":"}
MATHCAL = {"G": "\U0001d4a2"}


def strip_comments(src: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in src.split("\n"))


@dataclass
class Run:
    text: str
    fmt: frozenset = frozenset()


def _group(s: str, i: int) -> tuple[str, int]:
    """Return the argument at s[i] (brace group or one token) and new i."""
    while i < len(s) and s[i] == " ":
        i += 1
    if s[i] == "{":
        j = _brace_end(s, i)
        return s[i + 1:j - 1], j
    if s[i] == "\\":
        m = re.match(r"\\([A-Za-z]+|.)", s[i:])
        return m.group(0), i + m.end()
    return s[i], i + 1


def math_runs(src: str, fmt: frozenset = frozenset(),
              script: bool = False) -> list[Run]:
    """Inline math to Word runs: italic variables, sub/superscripts."""
    atoms: list[tuple[str, frozenset, str]] = []  # (text, fmt, kind)
    i = 0
    space_next = False

    def add(text, f, kind):
        nonlocal space_next
        if space_next and kind == "atom":
            atoms.append((" ", fmt, "space"))
        space_next = False
        atoms.append((text, f, kind))

    while i < len(src):
        c = src[i]
        if c.isspace():
            i += 1
            continue
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", src[i:])
            name = m.group(1)
            i += m.end()
            if name in ("{", "}"):
                add(name, fmt, "open" if name == "{" else "close")
            elif name in (",", ";", " "):
                continue
            elif name == "qquad":
                add("  ", fmt, "space")
            elif name in MATH_SYMBOLS:
                sym = MATH_SYMBOLS[name]
                if sym in MATH_OPS:
                    add(sym, fmt, "op")
                elif name == "ldots":
                    add(sym, fmt, "atom")
                else:
                    add(sym, fmt | {"i"}, "atom")
            elif name in MATH_FUNCS:
                add(name, fmt, "atom")
                if name == "arg":
                    atoms.append((" ", fmt, "space"))
                    continue
                space_next = "pending"
            elif name in MATH_TEXT:
                arg, i = _group(src, i)
                add(arg, fmt, "atom")
            elif name == "mathcal":
                arg, i = _group(src, i)
                if arg not in MATHCAL:
                    raise ConvertError(f"\\mathcal{{{arg}}} not supported")
                add(MATHCAL[arg], fmt, "atom")
            elif name in MATH_ACCENTS:
                arg, i = _group(src, i)
                if not (len(arg) == 1 and arg.isalpha()):
                    raise ConvertError(f"\\{name}{{{arg}}} not supported")
                add(arg + MATH_ACCENTS[name], fmt | {"i"}, "atom")
            else:
                raise ConvertError(f"math macro \\{name} not supported "
                                   f"in ${src}$")
            continue
        if c in "_^":
            arg, i = _group(src, i + 1)
            flag = "sub" if c == "_" else "sup"
            for r in math_runs(arg, fmt | {flag}, script=True):
                atoms.append((r.text, r.fmt, "script"))
            if space_next == "pending":
                space_next = True
            continue
        if space_next == "pending":
            space_next = True
        if c.isalpha():
            add(c, fmt | {"i"}, "atom")
        elif c.isdigit() or c == ".":
            add(c, fmt, "atom")
        elif c == "-":
            add(MINUS, fmt, "op")
        elif c in "=<>+:|":
            add(c, fmt, "op")
        elif c == ",":
            add(",", fmt, "comma")
        elif c in "()[]/*'":
            add(c, fmt, "open" if c in "([" else "atom")
        else:
            raise ConvertError(f"math character {c!r} not supported in "
                               f"${src}$")
        i += 1

    out: list[Run] = []
    prev_kind = None
    for text, f, kind in atoms:
        if kind == "op" and not script:
            unary = prev_kind in (None, "op", "open", "comma") and text in (
                MINUS, "+")
            if unary:
                out.append(Run(text, f))
            else:
                out.append(Run(f" {text} ", f))
        elif kind == "comma" and not script:
            out.append(Run(", ", f))
        else:
            out.append(Run(text, f))
        prev_kind = kind if kind != "script" else "atom"
    return out


class Context:
    """Numbers for labels and the citation formatter."""

    def __init__(self, refs: dict[str, Ref]):
        self.refs = refs
        self.sections: dict[str, tuple[str, str]] = {}  # label->(num,title)
        self.numbers: dict[str, str] = {}  # tab/fig/alg/eq/lim labels
        self.cited: list[str] = []

    def ref_text(self, label: str) -> str:
        if label in self.sections:
            num, title = self.sections[label]
            return num if NUMBER_HEADINGS else f"\u201c{title}\u201d"
        if label in self.numbers:
            return self.numbers[label]
        raise ConvertError(f"\\ref{{{label}}} has no target")

    def cite_runs(self, kind: str, keys: list[str]) -> list[Run]:
        for k in keys:
            if k not in self.refs:
                raise ConvertError(f"\\cite key {k} not in refs.bib")
            self.cited.append(k)
        if kind == "citet":
            if len(keys) != 1:
                raise ConvertError("\\citet with several keys")
            return [Run(t, frozenset({"i"}) if it else frozenset())
                    for t, it in self.refs[keys[0]].narrative]
        parts = sorted((self.refs[k] for k in keys),
                       key=lambda r: Ref.text(r.paren).lower())
        runs = [Run("(")]
        for n, r in enumerate(parts):
            if n:
                runs.append(Run("; "))
            runs += [Run(t, frozenset({"i"}) if it else frozenset())
                     for t, it in r.paren]
        runs.append(Run(")"))
        return runs


def inline(s: str, ctx: Context, fmt: frozenset = frozenset()) -> list[Run]:
    runs: list[Run] = []
    i = 0
    flags = {"textbf": "b", "emph": "i", "texttt": "tt"}
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+)", s[i:])
            if not m:
                ch = s[i + 1]
                if ch in INLINE_ESCAPES:
                    runs.append(Run(INLINE_ESCAPES[ch], fmt))
                    i += 2
                    continue
                raise ConvertError(f"escape \\{ch} not supported: {s!r}")
            name = m.group(1)
            if name not in INLINE_MACROS:
                raise ConvertError(f"macro \\{name} not supported in: "
                                   f"{s[:80]!r}")
            i += m.end()
            arg, i = _group(s, i)
            if name in flags:
                runs += inline(arg, ctx, fmt | {flags[name]})
            elif name == "url":
                runs.append(Run(arg, fmt | {"url"}))
            elif name in ("citep", "citet"):
                keys = [k.strip() for k in arg.split(",")]
                runs += [Run(r.text, r.fmt | fmt)
                         for r in ctx.cite_runs(name, keys)]
            elif name == "ref":
                runs.append(Run(ctx.ref_text(arg), fmt))
            elif name == "eqref":
                runs.append(Run("(" + ctx.ref_text(arg) + ")", fmt))
            # \label: nothing to print
            continue
        if c == "$":
            j = s.index("$", i + 1)
            runs += math_runs(s[i + 1:j], fmt)
            i = j + 1
            continue
        for pat, rep in (("---", "\u2014"), ("--", "\u2013"),
                         ("``", "\u201c"), ("''", "\u201d"), ("~", NBSP)):
            if s.startswith(pat, i):
                runs.append(Run(rep, fmt))
                i += len(pat)
                break
        else:
            if c in "{}":
                raise ConvertError(f"bare brace in: {s[:80]!r}")
            runs.append(Run(c, fmt))
            i += 1
    merged: list[Run] = []
    for r in runs:
        if merged and merged[-1].fmt == r.fmt and "url" not in r.fmt:
            merged[-1] = Run(merged[-1].text + r.text, r.fmt)
        else:
            merged.append(r)
    return merged


def tex_plain(s: str, ctx: Context) -> str:
    """Plain text of a LaTeX snippet, by regex, independent of inline().

    Allowed build differences are applied through the same mapping as the
    DOCX: citations (APA), section numbers, equation/table numbers, and
    inline math (shared math_runs). Everything else is literal.
    """
    s = re.sub(r"\\label\{[^}]*\}", "", s)

    def cite(m):
        keys = [k.strip() for k in m.group(2).split(",")]
        save = list(ctx.cited)
        out = "".join(r.text for r in ctx.cite_runs("cite" + m.group(1),
                                                     keys))
        ctx.cited = save
        return out

    s = re.sub(r"\\cite([pt])\{([^}]*)\}", cite, s)
    s = re.sub(r"\\eqref\{([^}]*)\}",
               lambda m: "(" + ctx.ref_text(m.group(1)) + ")", s)
    s = re.sub(r"\\ref\{([^}]*)\}", lambda m: ctx.ref_text(m.group(1)), s)
    s = re.sub(r"\$([^$]*)\$",
               lambda m: "".join(r.text for r in math_runs(m.group(1))), s)
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"\\(?:textbf|emph|texttt|url)\{([^{}]*)\}", r"\1", s)
    for a, b in (("\\%", "%"), ("\\_", "_"), ("\\&", "&"), ("---", "\u2014"),
                 ("--", "\u2013"), ("``", "\u201c"), ("''", "\u201d"),
                 ("~", " ")):
        s = s.replace(a, b)
    if "\\" in s:
        raise ConvertError(f"tex_plain left a macro: {s[:80]!r}")
    return norm_space(s)


def norm_space(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace(NBSP, " ")).strip()


@dataclass
class Block:
    kind: str
    data: dict


def parse_env(name: str, body: str) -> Block:
    if name == "figure":
        m = re.search(r"\\includegraphics\[width=([\d.]+)\\linewidth\]"
                      r"\{([^}]+)\}", body)
        cap = _macro_arg(body, "caption")
        lab = _macro_arg(body, "label")
        return Block("figure", {"width": float(m.group(1)),
                                "path": m.group(2), "caption": cap,
                                "label": lab})
    if name == "algorithm":
        cap = _macro_arg(body, "caption")
        lab = _macro_arg(body, "label")
        inner = re.search(r"\\begin\{algorithmic\}\[1\](.*)"
                          r"\\end\{algorithmic\}", body, re.S).group(1)
        lines = [ln.strip() for ln in inner.split("\n") if ln.strip()]
        return Block("algorithm", {"caption": cap, "label": lab,
                                   "lines": lines})
    if name == "align":
        eqs = []
        for piece in re.split(r"\\\\\s*\n", body):
            piece = piece.strip()
            if not piece:
                continue
            lab = re.search(r"\\label\{([^}]+)\}", piece).group(1)
            tex = re.sub(r"\\label\{[^}]+\}", "", piece)
            tex = tex.replace("&&", "\\qquad").replace("&", "")
            eqs.append({"label": lab, "tex": norm_space(tex)})
        return Block("equations", {"eqs": eqs})
    if name == "abstract":
        # Replaced by paper/aip/abstract_aip.tex; kept for the record only.
        return Block("abstract", {"text": norm_space(body)})
    if name in ("enumerate", "itemize"):
        items = []
        for raw in re.split(r"\\item\b", body)[1:]:
            raw = raw.strip()
            lab = None
            m = re.match(r"\\label\{([^}]+)\}\s*", raw)
            if m:
                lab = m.group(1)
                raw = raw[m.end():]
            items.append({"label": lab, "text": norm_space(raw)})
        return Block("list", {"ordered": name == "enumerate",
                              "items": items})
    raise ConvertError(f"environment {name} not supported")


def _macro_arg(s: str, name: str) -> str:
    i = s.index("\\" + name + "{") + len(name) + 1
    return s[i + 1:_brace_end(s, i) - 1]


def parse_blocks(src: str) -> list[Block]:
    lines = strip_comments(src).split("\n")
    out: list[Block] = []
    buf: list[str] = []
    runin: list[str] = []

    def flush():
        if buf:
            text = norm_space(" ".join(buf))
            if runin:
                text = "\\textbf{" + runin.pop() + "} " + text
            out.append(Block("para", {"text": text}))
            buf.clear()

    i = 0
    while i < len(lines):
        s = lines[i].strip()
        i += 1
        if not s:
            flush()
            continue
        m = re.match(r"\\(section|subsection|subsubsection)(\*?)\{(.*)\}$",
                     s)
        if m:
            flush()
            level = {"section": 1, "subsection": 2, "subsubsection": 3}
            out.append(Block("heading", {"level": level[m.group(1)],
                                         "title": m.group(3),
                                         "star": bool(m.group(2)),
                                         "label": None}))
            continue
        m = re.match(r"\\label\{([^}]+)\}$", s)
        if m and not buf and out and out[-1].kind == "heading":
            out[-1].data["label"] = m.group(1)
            continue
        m = re.match(r"\\paragraph\{(.*?)\}\s*(.*)$", s)
        if m:
            flush()
            runin.append(m.group(1))
            buf.append(m.group(2))
            continue
        m = re.match(r"\\input\{tables/(\w+)\}$", s)
        if m:
            flush()
            out.append(Block("table", {"name": m.group(1)}))
            continue
        m = re.match(r"\\begin\{(\w+)\}", s)
        if m:
            flush()
            name = m.group(1)
            body = [s[m.end():]]
            while not lines[i].strip().startswith("\\end{" + name + "}"):
                body.append(lines[i])
                i += 1
            i += 1
            out.append(parse_env(name, "\n".join(body)))
            continue
        buf.append(s)
    flush()
    return out


def read_sections() -> dict[str, list[Block]]:
    main = (TEX / "main.tex").read_text(encoding="utf-8")
    names = re.findall(r"\\input\{sections/(\w+)\}", main)
    return {n: parse_blocks((TEX / "sections" / f"{n}.tex").read_text(
        encoding="utf-8")) for n in names}


def latex_title() -> str:
    main = (TEX / "main.tex").read_text(encoding="utf-8")
    return re.search(r"^\\title\{(.*)\}$", main, re.M).group(1)


def keywords_from_tex() -> list[str]:
    src = (TEX / "sections" / "00_abstract.tex").read_text(encoding="utf-8")
    line = re.search(r"\\textbf\{Keywords:\}\s*(.*)$", src, re.M).group(1)
    return [k.strip() for k in line.split(";")]


def tex_table_caption(name: str) -> str:
    return _macro_arg((TEX / "tables" / f"{name}.tex").read_text(
        encoding="utf-8"), "caption")


# ---------------------------------------------------------------------------
# Document outline: AIP order, numbers, label table
# ---------------------------------------------------------------------------

def build_outline(sec: dict[str, list[Block]]):
    """Return (outline blocks, data availability source, latex numbers)."""
    latex_nums: dict[str, str] = {}
    counters = [0, 0, 0]
    for blocks in sec.values():
        for b in blocks:
            if b.kind == "heading" and not b.data["star"]:
                lv = b.data["level"]
                counters[lv - 1] += 1
                for k in range(lv, 3):
                    counters[k] = 0
                num = ".".join(str(c) for c in counters[:lv])
                b.data["latex_num"] = num
                if b.data["label"]:
                    latex_nums[b.data["label"]] = num

    def demote(blocks, title):
        h = blocks[0]
        assert h.kind == "heading" and h.data["level"] == 1
        h.data["level"] = 2
        h.data["title_docx"] = title
        return blocks

    concl = sec["07_conclusion"]
    star = next(k for k, b in enumerate(concl)
                if b.kind == "heading" and b.data["star"])
    da = [b.data["text"] for b in concl[star + 1:]]
    if len(da) != 1:
        raise ConvertError("Data availability must be one paragraph")
    outline = (
        sec["01_introduction"]
        + demote(sec["02_related_work"], "Literature review")
        + sec["03_data_protocol"]
        + sec["04_results"]
        + sec["05_discussion"]
        + demote(sec["06_limitations"], "Limitations")
        + concl[:star]
    )
    # DOCX only: Figure 1 (leakage_audit.png, 12.5 cm) goes above Table 1.
    # Below Table 1 it did not fit on page 6 and left about 28% of the
    # page blank. The LaTeX order is unchanged.
    fig_i = next(k for k, b in enumerate(outline) if b.kind == "figure"
                 and b.data["path"].endswith("leakage_audit.png"))
    tab_i = next(k for k, b in enumerate(outline) if b.kind == "table"
                 and b.data["name"] == "leakage")
    assert fig_i == tab_i + 1, "Figure 1 is not directly after Table 1"
    outline.insert(tab_i, outline.pop(fig_i))
    for b in outline:
        if b.kind == "heading":
            b.data.setdefault(
                "title_docx", TITLE_MAP.get(b.data["title"], b.data["title"]))
    return outline, da[0], latex_nums


def number_outline(outline, ctx: Context) -> list[dict]:
    rows = []
    counters = [0, 0, 0]
    tab = fig = alg = eq = 0
    for b in outline:
        d = b.data
        if b.kind == "heading":
            lv = d["level"]
            counters[lv - 1] += 1
            for k in range(lv, 3):
                counters[k] = 0
            d["num"] = ".".join(str(c) for c in counters[:lv])
            if d["label"]:
                ctx.sections[d["label"]] = (d["num"], d["title_docx"])
            rows.append(d)
        elif b.kind == "table":
            tab += 1
            d["num"] = tab
            ctx.numbers["tab:" + d["name"]] = str(tab)
        elif b.kind == "figure":
            fig += 1
            d["num"] = fig
            ctx.numbers[d["label"]] = str(fig)
        elif b.kind == "algorithm":
            alg += 1
            d["num"] = alg
            ctx.numbers[d["label"]] = str(alg)
        elif b.kind == "equations":
            for e in d["eqs"]:
                eq += 1
                e["num"] = eq
                ctx.numbers[e["label"]] = str(eq)
        elif b.kind == "list":
            for n, it in enumerate(d["items"], 1):
                if it["label"]:
                    ctx.numbers[it["label"]] = str(n)
    # Table labels in the .tex tables are tab:<file name> except two.
    for name in ("subgroups_socio",):
        assert "tab:" + name in ctx.numbers
    return rows


# ---------------------------------------------------------------------------
# Equations as images
# ---------------------------------------------------------------------------

def render_equation(tex: str, num: int) -> Path:
    EQ_DIR.mkdir(parents=True, exist_ok=True)
    png = EQ_DIR / f"eq{num:02d}.png"
    stamp = EQ_DIR / f"eq{num:02d}.sha256"
    doc = (
        "\\documentclass[11pt,border=1pt]{standalone}\n"
        "\\usepackage[T1]{fontenc}\\usepackage{lmodern}\n"
        "\\usepackage{amsmath,amssymb}\n"
        "\\begin{document}$\\displaystyle " + tex + "$\\end{document}\n"
    )
    digest = hashlib.sha256(doc.encode()).hexdigest()
    if png.exists() and stamp.exists() and stamp.read_text() == digest:
        return png
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "eq.tex").write_text(doc, encoding="utf-8")
        subprocess.run(["pdflatex", "-interaction=nonstopmode",
                        "-halt-on-error", "eq.tex"], cwd=tmp, check=True,
                       capture_output=True)
        subprocess.run(["pdftoppm", "-r", "600", "-png", "-singlefile",
                        "eq.pdf", "eq"], cwd=tmp, check=True)
        shutil.copy(Path(tmp) / "eq.png", png)
    stamp.write_text(digest)
    return png


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[16:24]
    return (int.from_bytes(data[:4], "big"), int.from_bytes(data[4:], "big"))


# ---------------------------------------------------------------------------
# DOCX writing helpers
# ---------------------------------------------------------------------------

def set_serif(style) -> None:
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for attr in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
        fonts.attrib.pop(qn("w:" + attr), None)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn("w:" + attr), SERIF)


def prepare_template() -> docx.Document:
    doc = docx.Document(str(TEMPLATE))
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)
    styles = doc.styles
    for name in ("Normal", "Heading 1", "Heading 2", "Heading 3",
                 "Fig + Tab", "References", "List Paragraph",
                 "Text příspěvku", "Header", "Footer"):
        set_serif(styles[name])
    styles["Normal"].font.size = Pt(11)
    # The theme default (Calibri) must not leak through anywhere.
    defaults = doc.styles.element.find(qn("w:docDefaults"))
    rfonts = defaults.find(qn("w:rPrDefault")).find(qn("w:rPr")).find(
        qn("w:rFonts"))
    for attr in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
        rfonts.attrib.pop(qn("w:" + attr), None)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rfonts.set(qn("w:" + attr), SERIF)
    cp = doc.core_properties
    cp.author = AUTHOR
    cp.last_modified_by = AUTHOR
    cp.title = latex_title()
    cp.subject = "Manuscript for Acta Informatica Pragensia"
    cp.keywords = "; ".join(keywords_from_tex())
    cp.comments = ""
    return doc


def add_hyperlink(p, url: str, text: str, size: float | None = None):
    r_id = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), r_id)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    st = OxmlElement("w:rStyle")
    st.set(qn("w:val"), "Hypertextovodkaz")
    rpr.append(st)
    if size:
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size * 2)))
        rpr.append(sz)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    h.append(r)
    p._p.append(h)


def write_runs(p, runs, size: float | None = None) -> None:
    for r in runs:
        if "url" in r.fmt:
            add_hyperlink(p, r.text, r.text, size)
            continue
        parts = r.text.split("\n")
        for k, part in enumerate(parts):
            run = p.add_run(part)
            if k < len(parts) - 1:
                run.add_break()
            run.bold = True if "b" in r.fmt else None
            run.italic = True if "i" in r.fmt else None
            if "tt" in r.fmt:
                run.font.name = "Courier New"
                if not size:
                    run.font.size = Pt(10)  # AIP: source code 10 pt
            if "sub" in r.fmt:
                run.font.subscript = True
            if "sup" in r.fmt:
                run.font.superscript = True
            if size:
                run.font.size = Pt(size)


def no_numbering(p) -> None:
    ppr = p._p.get_or_add_pPr()
    num = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    nid = OxmlElement("w:numId")
    nid.set(qn("w:val"), "0")
    num.append(ilvl)
    num.append(nid)
    style = ppr.find(qn("w:pStyle"))
    if style is not None:
        style.addnext(num)
    else:
        ppr.insert(0, num)


def set_cell_borders(cell, **edges) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    borders = tcpr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcpr.append(borders)
    for edge, sz in edges.items():
        el = OxmlElement("w:" + edge)
        if sz:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
        else:
            el.set(qn("w:val"), "nil")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)


# Child order of w:tblPr in the OOXML schema; new elements go in this order.
TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual",
               "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc",
               "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout",
               "tblCellMar", "tblLook", "tblCaption", "tblDescription"]


def tblpr_put(tblpr, el) -> None:
    name = el.tag.split("}")[1]
    idx = TBLPR_ORDER.index(name)
    for child in tblpr:
        cname = child.tag.split("}")[1]
        if cname in TBLPR_ORDER and TBLPR_ORDER.index(cname) > idx:
            child.addprevious(el)
            return
    tblpr.append(el)


CELL_MARGIN_TW = 17  # top and bottom cell margin, 0.03 cm


def set_cell_margins(table, top: int, bottom: int) -> None:
    mar = OxmlElement("w:tblCellMar")
    for edge, v in (("top", top), ("left", 108), ("bottom", bottom),
                    ("right", 108)):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr_put(table._tbl.tblPr, mar)


def set_table_borders(table, top: int, bottom: int) -> None:
    tblpr = table._tbl.tblPr
    old = tblpr.find(qn("w:tblBorders"))
    if old is not None:
        tblpr.remove(old)
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        sz = {"top": top, "bottom": bottom}.get(edge, 0)
        el.set(qn("w:val"), "single" if sz else "none")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        b.append(el)
    tblpr_put(tblpr, b)


def set_widths(table, widths_twips: list[int]) -> None:
    tblpr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblpr_put(tblpr, layout)
    grid = table._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths_twips,
                     strict=True):
        gc.set(qn("w:w"), str(w))
    for row in table.rows:
        tcs = row._tr.tc_lst
        col = 0
        for tc in tcs:
            span = tc.grid_span
            w = sum(widths_twips[col:col + span])
            tcpr = tc.get_or_add_tcPr()
            tcw = tcpr.find(qn("w:tcW"))
            if tcw is None:
                tcw = OxmlElement("w:tcW")
                tcpr.insert(0, tcw)
            tcw.set(qn("w:w"), str(w))
            tcw.set(qn("w:type"), "dxa")
            col += span


def caption_par(doc, label: str, runs, keep_next: bool):
    p = doc.add_paragraph(style="Fig + Tab")
    write_runs(p, [Run(label, frozenset({"b"}))] + [Run(" ")] + runs
               + [Run(" Source: Authors.")])
    p.paragraph_format.keep_with_next = keep_next
    return p


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

@dataclass
class Manifest:
    """Expected plain text of every non-empty body paragraph, in order."""
    items: list = field(default_factory=list)

    def add(self, expected: str, origin: str):
        self.items.append((norm_space(expected), origin))


def add_par(doc, man, ctx, src, origin, style="Normal", prefix=None,
            prefix_plain="", size=None):
    p = doc.add_paragraph(style=style)
    runs = inline(src, ctx)
    if prefix:
        runs = prefix + runs
    write_runs(p, runs, size)
    man.add(prefix_plain + tex_plain(src, ctx), origin)
    return p


def ems(text: str) -> float:
    """Rough text width in characters; capitals count wider."""
    return sum(1.35 if c.isupper() else 1.0 for c in text)


def add_data_table(doc, T: dict) -> None:
    ncol = len(T["align"])
    rows = T["rows"]
    content = [(r[0], r[1], r[2] if len(r) > 2 else T["align"])
               for r in rows if r[0] != "gap"]
    gap_before = set()
    n = 0
    for k, *_ in rows:
        if k == "gap":
            gap_before.add(n)
        else:
            n += 1
    table = doc.add_table(rows=len(content), cols=ncol)
    table.style = doc.styles["Table Grid"]
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, top=8, bottom=8)
    set_cell_margins(table, CELL_MARGIN_TW, CELL_MARGIN_TW)
    size = T["size"]
    # Column widths: wide enough for the body and, if the text width
    # allows, for the header on one line; never below the longest header
    # word. Widths only, no text is changed.
    body_c = [1] * ncol
    word_c = [1] * ncol
    head_c = [1] * ncol
    for kind, cells, _ in content:
        if kind == "panel":
            continue
        for j, text in enumerate(cells):
            if kind == "header":
                head_c[j] = max(head_c[j], ems(text))
                word_c[j] = max(word_c[j],
                                max(ems(x) for x in text.split()))
            else:
                body_c[j] = max(body_c[j],
                                max(ems(x) for x in text.split("\n")))
    per_char = size * 0.55 * 20  # twips per character, rough
    pad = 2 * 108 + 60
    limit = int(TEXT_WIDTH_CM / 2.54 * 1440)
    low = [int(max(b, w) * per_char + pad)
           for b, w in zip(body_c, word_c, strict=True)]
    high = [int(max(b, h) * per_char + pad)
            for b, h in zip(body_c, head_c, strict=True)]
    if sum(high) <= limit:
        natural = high
    elif sum(low) <= limit:
        share = (limit - sum(low)) / (sum(high) - sum(low))
        natural = [int(lo + (hi - lo) * share)
                   for lo, hi in zip(low, high, strict=True)]
    else:
        scale = (limit - pad * ncol) / (sum(low) - pad * ncol)
        natural = [int((w - pad) * scale + pad) for w in low]
    for r, (kind, cells, align) in enumerate(content):
        row = table.rows[r]
        row_tr_pr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        row_tr_pr.append(cant)
        # Row height at least one line plus both cell margins, so no glyph
        # touches a rule. The value is in twips, 1.15 line spacing.
        row_h = OxmlElement("w:trHeight")
        row_h.set(qn("w:val"), str(round(size * 1.15 * 20)
                                   + 2 * CELL_MARGIN_TW))
        row_h.set(qn("w:hRule"), "atLeast")
        row_tr_pr.append(row_h)
        if kind == "panel":
            cell = row.cells[0].merge(row.cells[-1])
            targets = [(cell, cells[0], "l", {"b"})]
            if r > 0:
                for c in row.cells[:1]:
                    set_cell_borders(c, top=8)
        else:
            targets = [(row.cells[j], cells[j], align[j], set())
                       for j in range(ncol)]
        for cell, text, al, extra in targets:
            p = cell.paragraphs[0]
            pf = p.paragraph_format
            pf.space_before = Pt(4 if r in gap_before else 1)
            pf.space_after = Pt(1)
            pf.line_spacing = 1.0
            # keep the rows of one table together (not a body paragraph)
            pf.keep_with_next = r < len(content) - 1
            p.alignment = (WD_ALIGN_PARAGRAPH.RIGHT if al == "r"
                           else WD_ALIGN_PARAGRAPH.LEFT)
            write_runs(p, [Run(text, frozenset(extra))], size)
            if kind == "header":
                set_cell_borders(cell, bottom=4)
                prev = content[r - 1][0] if r else None
                if prev == "panel":
                    set_cell_borders(cell, top=8)
    set_widths(table, natural)


def build(refresh_crossref: bool) -> dict:
    bib = parse_bib((TEX / "refs.bib").read_text(encoding="utf-8"))
    cache = crossref_records(bib, refresh_crossref)
    filled = fill_from_crossref(bib, cache)
    refs = {k: build_ref(k, e) for k, e in bib.items()}
    ctx = Context(refs)

    sec = read_sections()
    outline, da_src, latex_nums = build_outline(sec)
    headings = number_outline(outline, ctx)
    tables = docx_tables.build_all()

    doc = prepare_template()
    man = Manifest()

    # Front matter ------------------------------------------------------
    title = latex_title()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    write_runs(p, [Run(title, frozenset({"b"}))], size=16)
    man.add(title, "main.tex \\title")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    write_runs(p, [Run(AUTHOR + " "), Run("1*", frozenset({"sup"}))])
    man.add(AUTHOR + " 1*", "generated: author line (no ORCID)")
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    write_runs(p, [Run("1", frozenset({"sup"})), Run(" " + AFFILIATION)])
    man.add("1 " + AFFILIATION, "generated: affiliation")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    corr = f" Correspondence: {AUTHOR} ({EMAIL})"
    write_runs(p, [Run("*", frozenset({"sup"})), Run(corr)])
    man.add("*" + corr, "generated: correspondence")
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    write_runs(p, [Run("Abstract:", frozenset({"b"}))])
    man.add("Abstract:", "generated: label")
    abstract_src = strip_comments(
        (AIP / "abstract_aip.tex").read_text(encoding="utf-8"))
    abstract_pars = [norm_space(x) for x in re.split(r"\n\s*\n",
                                                    abstract_src)
                     if x.strip()]
    for src in abstract_pars:
        p = add_par(doc, man, ctx, src, "abstract_aip.tex")
        p.paragraph_format.left_indent = Cm(1.25)
    doc.add_paragraph()
    kws = [k[0].upper() + k[1:] for k in keywords_from_tex()]
    kw_text = "; ".join(kws) + "."
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    write_runs(p, [Run("Keywords:", frozenset({"b"})), Run(" " + kw_text)])
    man.add("Keywords: " + kw_text, "00_abstract.tex keywords (mapped)")

    # Declarations --------------------------------------------------------
    h = doc.add_paragraph("Additional Information and Declarations",
                          style="Heading 1")
    no_numbering(h)
    man.add("Additional Information and Declarations", "generated: H1")
    decl_src = strip_comments(
        (AIP / "declarations.tex").read_text(encoding="utf-8"))
    for src in [norm_space(x) for x in re.split(r"\n\s*\n", decl_src)
                if x.strip()]:
        src = src.replace("@DATA_AVAILABILITY@", da_src)
        add_par(doc, man, ctx, src, "declarations.tex"
                + (" + 07_conclusion.tex" if "Data Availability" in src
                   else ""))

    # Body -----------------------------------------------------------------
    for b in outline:
        d = b.data
        if b.kind == "heading":
            style = f"Heading {d['level']}"
            h = doc.add_paragraph(d["title_docx"], style=style)
            h.paragraph_format.keep_with_next = True
            if not NUMBER_HEADINGS:
                no_numbering(h)
            man.add(d["title_docx"], f"heading {d['title']}")
        elif b.kind == "para":
            add_par(doc, man, ctx, d["text"], "section paragraph")
        elif b.kind == "list":
            for n, it in enumerate(d["items"], 1):
                mark = f"{n}." if d["ordered"] else "\u2022"
                add_par(doc, man, ctx, it["text"], "list item",
                        style="List Paragraph",
                        prefix=[Run(mark + "\t")])
        elif b.kind == "table":
            T = tables[d["name"]]
            cap_src = tex_table_caption(d["name"])
            if norm_space(cap_src) != norm_space(T["caption"]):
                raise ConvertError(f"caption of {d['name']} differs from "
                                   "the .tex table")
            label = f"Table {d['num']}:"
            caption_par(doc, label, inline(cap_src, ctx), True)
            man.add(f"{label} {tex_plain(cap_src, ctx)} Source: Authors.",
                    f"tables/{d['name']}.tex caption")
            add_data_table(doc, T)
            if T["note"]:
                p = add_par(doc, man, ctx, T["note"], "table note",
                            size=9)
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(3)
            else:
                doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif b.kind == "figure":
            p = doc.add_paragraph(style="Text příspěvku")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            width = FIGURE_WIDTH_CM.get(
                Path(d["path"]).name, d["width"] * TEXT_WIDTH_CM)
            width = min(width, TEXT_WIDTH_CM)
            p.add_run().add_picture(str(TEX / d["path"]), width=Cm(width))
            label = f"Figure {d['num']}:"
            caption_par(doc, label, inline(d["caption"], ctx), False)
            man.add(f"{label} {tex_plain(d['caption'], ctx)} "
                    "Source: Authors.", "figure caption")
        elif b.kind == "algorithm":
            add_algorithm(doc, man, ctx, d)
        elif b.kind == "equations":
            for e in d["eqs"]:
                add_equation(doc, e, man)

    # References ---------------------------------------------------------
    h = doc.add_paragraph("References", style="Heading 1")
    no_numbering(h)
    man.add("References", "generated: H1")
    cited = set(ctx.cited)
    ordered = sorted((refs[k] for k in cited), key=Ref.sort_key)
    for r in ordered:
        p = doc.add_paragraph(style="References")
        for run in r.full:
            if len(run) == 3:
                add_hyperlink(p, run[2], run[0])
            else:
                write_runs(p, [Run(run[0], frozenset({"i"}) if run[1]
                                   else frozenset())])
        man.add(Ref.text(r.full), f"refs.bib {r.key}")

    doc.save(str(OUT_DOCX))
    return {
        "ctx": ctx, "man": man, "headings": headings, "outline": outline,
        "latex_nums": latex_nums, "bib": bib, "refs": refs,
        "ordered": ordered, "filled": filled, "tables": tables,
        "abstract_pars": abstract_pars, "keywords": kws,
    }


def add_algorithm(doc, man, ctx, d) -> None:
    label = f"Algorithm {d['num']}:"
    p = doc.add_paragraph(style="Fig + Tab")
    write_runs(p, [Run(label, frozenset({"b"})), Run(" ")]
               + inline(d["caption"], ctx))
    p.paragraph_format.keep_with_next = True
    man.add(f"{label} {tex_plain(d['caption'], ctx)}", "algorithm caption")
    n = 0
    depth = 0
    lines = d["lines"]
    for src in lines:
        bold = frozenset({"b"})
        m = re.match(r"\\(Require|Ensure)\s+(.*)$", src)
        if m:
            runs = [Run(m.group(1) + ":", bold), Run(" ")] + inline(
                m.group(2), ctx)
            plain = m.group(1) + ": " + tex_plain(m.group(2), ctx)
        else:
            n += 1
            num = f"{n}: " + "    " * depth
            m_for = re.match(r"\\For\{(.*)\}$", src)
            if m_for:
                runs = [Run(num), Run("for", bold), Run(" ")] + inline(
                    m_for.group(1), ctx) + [Run(" "), Run("do", bold)]
                plain = num + "for " + tex_plain(m_for.group(1), ctx) + " do"
                depth += 1
            elif src == "\\EndFor":
                depth -= 1
                num = f"{n}: " + "    " * depth
                runs = [Run(num), Run("end for", bold)]
                plain = num + "end for"
            else:
                m_st = re.match(r"\\State\s+(\\Return\s+)?(.*?)"
                                r"(?:\s*\\Comment\{(.*)\})?$", src)
                if not m_st:
                    raise ConvertError(f"algorithm line not supported: "
                                       f"{src}")
                runs = [Run(num)]
                plain = num
                if m_st.group(1):
                    runs += [Run("return", bold), Run(" ")]
                    plain += "return "
                runs += inline(m_st.group(2), ctx)
                plain += tex_plain(m_st.group(2), ctx)
                if m_st.group(3):
                    runs += [Run("    \u25b7 ")] + inline(m_st.group(3), ctx)
                    plain += " \u25b7 " + tex_plain(m_st.group(3), ctx)
        p = doc.add_paragraph(style="Programovy kod")
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = False
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        write_runs(p, runs)
        man.add(plain, "algorithm line")
    doc.add_paragraph()


MATH_NS = "http://www.w3.org/1998/Math/MathML"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
LIMIT_OPS = {"\u2211", "\u220f", "max", "min"}


def equation_latex(tex: str) -> str:
    """One align row as a single display formula: no label, no alignment
    marks, "&&" becomes a quad space."""
    tex = re.sub(r"\\label\{[^}]*\}", "", tex)
    tex = tex.replace("\\\\", "").strip().rstrip(",").strip()
    tex = tex.replace("&&", "\\quad").replace("&", "")
    return tex.strip()


def limits_mathml(mml: str) -> str:
    """Display-style limits: sum and max/min take their bounds above and
    below (munder, munderover), not as side scripts."""
    root = etree.fromstring(mml.encode("utf-8"))
    ns = "{" + MATH_NS + "}"
    for el in list(root.iter(ns + "msub", ns + "msubsup")):
        base = el[0]
        if base.tag != ns + "mo" or (base.text or "").strip() not in LIMIT_OPS:
            continue
        el.tag = ns + ("munder" if el.tag == ns + "msub" else "munderover")
    return etree.tostring(root, encoding="unicode")


def omml_equation(tex: str) -> str:
    """Equation as an m:oMath element string, Times New Roman 10 pt."""
    mml = latex2mathml.converter.convert(equation_latex(tex))
    omml = mathml2omml.convert(limits_mathml(mml))
    # mathml2omml 0.0.2 closes m:groupChrPr with </m:groupChr> (accent, as
    # in \bar y). That is not well-formed XML; the closing tag is repaired.
    omml = re.sub(r"(<m:groupChrPr>(?:(?!</m:groupChr>).)*?)</m:groupChr>"
                  r"(?=<m:e>)", r"\1</m:groupChrPr>", omml)
    root = etree.fromstring(
        f'<w:wrap xmlns:m="{M_NS}" xmlns:w="{W_NS}">{omml}</w:wrap>')
    rpr = (f'<w:rPr xmlns:w="{W_NS}"><w:rFonts w:ascii="{SERIF}" '
           f'w:hAnsi="{SERIF}" w:cs="{SERIF}"/><w:sz w:val="20"/>'
           '<w:szCs w:val="20"/></w:rPr>')
    for r in root.iter("{" + M_NS + "}r"):
        new = etree.fromstring(rpr)
        mpr = r.find("{" + M_NS + "}rPr")
        if mpr is not None:
            mpr.addnext(new)
        else:
            r.insert(0, new)
    return etree.tostring(root[0], encoding="unicode")


# "omml": editable Word equations (Times New Roman 10 pt). "png": the LaTeX
# render as an image. One value applies to all nine equations.
EQUATION_FORMAT = "stix"
_OMML: list[str] | None = None


def omml_for(e) -> str:
    """OMML of equation e (1-based number), checked against the .tex row."""
    global _OMML
    if _OMML is None:
        _OMML = latex_to_omml.omml_equations()
    rows = latex_to_omml.equation_rows()

    def key(x: str) -> str:
        return re.sub(r"\\qquad|\\quad|\\,|&|,$|\s+", "", x)

    if key(rows[e["num"] - 1]) != key(equation_latex(e["tex"])):
        raise ConvertError(f"equation {e['num']} differs from its .tex row")
    return _OMML[e["num"] - 1]


def equation_paragraph(doc, man, num: int, centred: bool):
    """Paragraph for one equation: [centre tab] equation, right tab, "(n)".
    The number is text; the equation object is put before it."""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(3)
    pf.space_after = Pt(3)
    pf.tab_stops.add_tab_stop(Cm(8), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    if centred:
        p.add_run("\t")
    num_run = p.add_run(f"\t({num})")
    num_run.font.size = Pt(10)
    man.add(f"({num})", f"equation ({num}) number")
    return p, num_run


def add_equation_omml(doc, e, man) -> None:
    """Word equation (OMML) in the paragraph, before the number."""
    _, num_run = equation_paragraph(doc, man, e["num"], centred=True)
    num_run._r.addprevious(parse_xml(omml_for(e)))


def add_equation_stix(doc, e, man) -> None:
    """Mathtext STIX image at 10 pt, before the number. Images wider than
    13.6 cm are left-aligned, so the number still fits on the right tab."""
    png = mathtext_equations.equation_pngs()[e["num"] - 1]
    width_px, _ = png_size(png)
    width_cm = width_px / mathtext_equations.DPI * 2.54
    p, num_run = equation_paragraph(doc, man, e["num"],
                                    centred=width_cm <= 13.6)
    run = p.add_run()
    run.add_picture(str(png), width=Inches(width_px / mathtext_equations.DPI))
    num_run._r.addprevious(run._r)
    _, height_px = png_size(png)
    height_cm = height_px / mathtext_equations.DPI * 2.54
    if height_cm > 0.6:
        # The number sits on the image bottom by default. Raise it by half
        # the image height (w:position is in half-points; 1 cm = 28.35 pt).
        rpr = num_run._r.get_or_add_rPr()
        pos = OxmlElement("w:position")
        pos.set(qn("w:val"), str(round(height_cm * 28.35)))
        rpr.insert_element_before(pos, "w:sz", "w:szCs", "w:highlight",
                                  "w:u", "w:effect", "w:bdr", "w:shd",
                                  "w:fitText", "w:vertAlign", "w:rtl",
                                  "w:cs", "w:em", "w:lang",
                                  "w:eastAsianLayout", "w:specVanish",
                                  "w:oMath")


def add_equation(doc, e, man) -> None:
    if EQUATION_FORMAT == "omml":
        add_equation_omml(doc, e, man)
    else:
        add_equation_stix(doc, e, man)


# ---------------------------------------------------------------------------
# Checks (all results go to REPORT.md)
# ---------------------------------------------------------------------------

def body_items(doc):
    """Body-level paragraphs and tables in document order."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


NUM_RE = re.compile(r"[+\-]?\d+(?:,\d{3})*(?:\.\d+)?")


def num_tokens(text: str) -> list[str]:
    text = (text.replace("$-$", "-").replace(MINUS, "-")
            .replace("\\%", "%").replace("\\_", "_"))
    text = re.sub(r"\\(?:begin|end)\{tabular\}(?:\[[a-z]\])?"
                  r"(?:\{[^{}]*(?:\{\}[^{}]*)*\})?", " ", text)
    text = re.sub(r"\\[A-Za-z]+", " ", text)
    text = text.replace("&", " ").replace("\\\\", " ")
    text = re.sub(r"\s+", " ", text)
    return NUM_RE.findall(text)


def tex_table_tokens(name: str) -> tuple[list[str], list[str]]:
    src = (TEX / "tables" / f"{name}.tex").read_text(encoding="utf-8")
    body = "".join(re.findall(r"\\toprule(.*?)\\bottomrule", src, re.S))
    note = re.search(r"\\footnotesize\\centering (.*?)\\par", src)
    return num_tokens(body), num_tokens(note.group(1)) if note else []


def run_checks(info: dict, docx_path: Path = OUT_DOCX
               ) -> list[tuple[str, bool, str]]:
    from docx.table import Table
    doc = docx.Document(str(docx_path))
    results: list[tuple[str, bool, str]] = []

    def check(name, ok, detail):
        results.append((name, bool(ok), detail))

    # 1. Page, margins, fonts
    sp = doc.element.body.find(qn("w:sectPr"))
    pg = sp.find(qn("w:pgSz"))
    mar = sp.find(qn("w:pgMar"))
    size = (pg.get(qn("w:w")), pg.get(qn("w:h")))
    margins = {k: mar.get(qn("w:" + k)) for k in
               ("top", "bottom", "left", "right")}
    normal = doc.styles["Normal"]
    nf = normal.element.rPr.find(qn("w:rFonts"))
    fonts = {a: nf.get(qn("w:" + a)) for a in ("ascii", "hAnsi", "cs",
                                               "eastAsia")}
    hfonts = {}
    for name in ("Heading 1", "Heading 2", "Heading 3", "Fig + Tab",
                 "References"):
        rf = doc.styles[name].element.rPr.find(qn("w:rFonts"))
        hfonts[name] = rf.get(qn("w:ascii"))
    ok = (size == ("11906", "16838")
          and set(margins.values()) == {"1417"}
          and set(fonts.values()) == {SERIF}
          and normal.font.size == Pt(11)
          and set(hfonts.values()) == {SERIF}
          and normal.font.name == SERIF)
    check("1 page/margins/font", ok,
          f"pgSz w x h = {size[0]} x {size[1]} twips; pgMar = {margins}; "
          f"Normal font.name = {normal.font.name!r}, size = "
          f"{normal.font.size.pt} pt, rFonts = {fonts}; other styles: "
          f"{hfonts}; Heading 1 bold = {doc.styles['Heading 1'].font.bold}")

    # 2. Abstract
    paras = doc.paragraphs
    texts = [p.text for p in paras]
    a0 = texts.index("Abstract:")
    abstract = []
    for t in texts[a0 + 1:]:
        if not t.strip():
            break
        abstract.append(t)
    labels = [t.split(":")[0] for t in abstract]
    words = sum(len(t.split()) for t in abstract)
    words_no_label = words - len(abstract)
    years = re.findall(r"\((?:19|20)\d\d\)", " ".join(abstract))
    sentences = [len(re.findall(r"[.!?](?:\s|$)", t.split(":", 1)[1]))
                 for t in abstract]
    want = ["Background", "Objective", "Methods", "Results", "Conclusion"]
    check("2 structured abstract",
          labels == want and words <= 300 and not years
          and all(1 <= s <= 3 for s in sentences),
          f"labels = {labels}; words = {words} with labels "
          f"({words_no_label} without); sentences per label = "
          f"{dict(zip(labels, sentences, strict=True))}; '(19xx)/(20xx)' "
          f"found: {years}")

    # 3 and 4. Tables
    items = list(body_items(doc))
    data_tables = []
    eq_tables = 0
    for k, it in enumerate(items):
        if isinstance(it, Table):
            prev = items[k - 1]
            ptext = getattr(prev, "text", "")
            m = re.match(r"Table (\d+):", ptext)
            if m:
                data_tables.append((int(m.group(1)), it, ptext, items[k + 1]))
            else:
                eq_tables += 1
    small = []
    pictures_in_tables = 0
    for num, t, _cap, _ in data_tables:
        pictures_in_tables += len(t._tbl.findall(".//" + qn("w:drawing")))
        for r in t._tbl.iter(qn("w:r")):
            sz = r.find(qn("w:rPr") + "/" + qn("w:sz"))
            val = int(sz.get(qn("w:val"))) / 2 if sz is not None else 11
            if val < 8:
                small.append((num, val))
    min_size = min(
        (int(s.get(qn("w:val"))) / 2 for _, t, _, _ in data_tables
         for s in t._tbl.iter(qn("w:sz"))), default=11)
    no_source = [n for n, _, cap, _ in data_tables if "Source:" not in cap]
    omml_count = len(doc.element.body.findall(".//" + qn("m:oMath")))
    if EQUATION_FORMAT == "omml":
        eq_ok = eq_tables == 0 and omml_count == 9
    else:
        # equations are pictures in paragraphs (counted in check 5)
        eq_ok = eq_tables == 0 and omml_count == 0
    check("3 tables",
          len(data_tables) == 8 and pictures_in_tables == 0 and not small
          and eq_ok
          and not no_source
          and [n for n, *_ in data_tables] == list(range(1, 9)),
          f"data tables = {len(data_tables)} (numbers "
          f"{[n for n, *_ in data_tables]}); equation layout tables = "
          f"{eq_tables}; m:oMath objects = {omml_count}; total w:tbl = "
          f"{len(doc.tables)}; pictures inside "
          f"data tables = {pictures_in_tables}; smallest font in data "
          f"tables = {min_size} pt; captions without 'Source:' = "
          f"{no_source}")

    name_by_num = {}
    for b in info["outline"]:
        if b.kind == "table":
            name_by_num[b.data["num"]] = b.data["name"]
    mism = []
    detail = []
    for num, t, _, after in data_tables:
        name = name_by_num[num]
        cells = []
        for tr in t._tbl.findall(qn("w:tr")):
            for tc in tr.findall(qn("w:tc")):
                cells.append("".join(x.text or "" for x in
                                     tc.iter(qn("w:t"))))
        got = num_tokens(" ".join(cells))
        want_body, want_note = tex_table_tokens(name)
        note_got = []
        if want_note:
            note_got = num_tokens(after.text)
        same = got == want_body and note_got == want_note
        if not same:
            mism.append(name)
        detail.append(f"T{num} {name}: {len(got)} tokens "
                      f"{'==' if same else '!='} .tex")
    check("4 table numbers == .tex", not mism,
          "; ".join(detail) + (f"; MISMATCH: {mism}" if mism else ""))

    # 5. Figures
    figs = []
    eq_pics = 0
    for k, it in enumerate(items):
        if isinstance(it, Table):
            continue
        if it._p.findall(".//" + qn("w:drawing")):
            nxt_text = getattr(items[k + 1], "text", "")
            if nxt_text.startswith("Figure "):
                figs.append(nxt_text[:12])
            else:
                eq_pics += 1
    fig_ok = (len(figs) == 6 and eq_pics == (9 if EQUATION_FORMAT == "stix"
                                             else 0)
              and all(f.startswith(f"Figure {n}:")
                      for n, f in enumerate(figs, 1)))
    check("5 figures", fig_ok,
          f"inline pictures outside tables = {len(figs)}; paragraph after "
          f"each = {figs}")

    # 6. References
    # The order is read from the DOCX paragraphs, not from info["ordered"],
    # so a swapped entry in the file fails here. Each paragraph is matched
    # to its bib key by its text, and the expected order comes from the
    # bib fields through apa_key().
    h = texts.index("References")
    ref_pars = [p for p in paras[h + 1:] if p.style.name == "References"]
    by_text = {Ref.text(r.full): r.key for r in info["ordered"]}
    doc_keys = [by_text.get(p.text) for p in ref_pars]
    bib = info["bib"]
    matched = None not in doc_keys
    in_order = matched and doc_keys == sorted(
        doc_keys, key=lambda k: apa_key(bib[k]))
    doc_text = "\n".join(texts)
    brackets = re.findall(r"\[\d+(?:[,\u2013-]\s*\d+)*\]", doc_text)
    cited = set(info["ctx"].cited)
    bib_keys = set(bib)
    check("6 references",
          len(ref_pars) == 21 and matched and in_order
          and not brackets and cited == bib_keys
          and len(set(doc_keys)) == 21,
          f"entries = {len(ref_pars)}; all matched to bib = {matched}; "
          f"order (APA 9.47) = {in_order}; key order = "
          f"{' '.join(k or '?' for k in doc_keys)}; numeric brackets in "
          f"text = {brackets}; cited keys = {len(cited)}, bib keys = "
          f"{len(bib_keys)}, cited-not-in-bib = {sorted(cited - bib_keys)}, "
          f"bib-not-cited = {sorted(bib_keys - cited)}")

    # 7. LaTeX residue in document.xml
    xml = doc.element.xml
    wt = "".join(x.text or "" for x in doc.element.iter(qn("w:t")))
    residue = {m: xml.count(m) for m in ("\\cite", "\\ref", "\\emph")}
    braces = [m.start() for m in re.finditer(r"[{}]", wt)]
    contexts = [wt[max(0, i - 25):i + 25] for i in braces]
    math_braces = sum(
        len(re.findall(r"\\[{}]", "".join(re.findall(r"\$[^$]*\$", s))))
        for s in all_inline_sources(info))
    backslash = wt.count("\\")
    check("7 no LaTeX residue",
          not any(residue.values()) and backslash == 0
          and len(braces) == math_braces,
          f"counts in document.xml: {residue}; backslashes in text = "
          f"{backslash}; braces in text = {len(braces)}, all from set "
          f"notation in inline math (sources have {math_braces} \\{{ or "
          f"\\}}); contexts: {contexts}")

    # 10. Plain-text identity, paragraph by paragraph
    got = [norm_space(re.sub(r"^(\d+\.|\u2022)\t", "", p.text))
           for p in body_paragraphs(doc) if p.text.strip()]
    exp = info["man"].items
    diffs = []
    for k in range(max(len(got), len(exp))):
        g = got[k] if k < len(got) else "<missing>"
        e, origin = exp[k] if k < len(exp) else ("<missing>", "")
        if g != e:
            diffs.append((k, origin, e[:120], g[:120]))
    check("10 paragraph text == .tex text", not diffs,
          f"{len(got)} DOCX paragraphs, {len(exp)} expected; differences: "
          f"{diffs[:5]}")
    return results


def body_paragraphs(doc):
    from docx.text.paragraph import Paragraph
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)


def all_inline_sources(info) -> list[str]:
    out = list(info["abstract_pars"])
    for b in info["outline"]:
        d = b.data
        if b.kind == "para":
            out.append(d["text"])
        elif b.kind == "list":
            out += [it["text"] for it in d["items"]]
        elif b.kind == "algorithm":
            out += d["lines"] + [d["caption"]]
        elif b.kind == "figure":
            out.append(d["caption"])
    return out


def render(info) -> dict:
    pdf = AIP / "main.pdf"
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", str(AIP), str(OUT_DOCX)], check=True,
                   capture_output=True)
    pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(
        ["pdfinfo", str(pdf)], capture_output=True, text=True,
        check=True).stdout).group(1))
    if PAGES_DIR.exists():
        shutil.rmtree(PAGES_DIR)
    PAGES_DIR.mkdir()
    subprocess.run(["pdftoppm", "-r", "110", "-png", str(pdf),
                    str(PAGES_DIR / "page")], check=True)
    page_text = []
    for n in range(1, pages + 1):
        page_text.append(subprocess.run(
            ["pdftotext", "-f", str(n), "-l", str(n), "-layout", str(pdf),
             "-"], capture_output=True, text=True, check=True).stdout)

    def find(pattern):
        for n, t in enumerate(page_text, 1):
            if re.search(pattern, t, re.M):
                return n
        return None

    where = {
        "title + abstract": 1,
        "Table 5": find(r"Table 5:"),
        "Figure 2": find(r"Figure 2:"),
        "References": find(r"^\s*References\s*$"),
    }
    # Heading numbers as printed by LibreOffice must match the numbers the
    # section references use.
    flat = "\n".join(norm_space(t) for t in "\n".join(page_text).split("\n"))
    missing = []
    for h in info["headings"]:
        words = h["title_docx"].split()
        pat = re.escape(h["num"]) + r"\s+" + r"\s+".join(
            re.escape(w) for w in words[:4])
        if not re.search(pat, flat):
            missing.append(f"{h['num']} {h['title_docx']}")
    digits = len(str(pages))
    return {"pages": pages, "where": where, "missing_headings": missing,
            "png": {k: PAGES_DIR / f"page-{v:0{digits}d}.png"
                    for k, v in where.items() if v}}


def latex_build_check() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "tex"
        shutil.copytree(TEX, dst)
        for f in ("main.bbl", "main.aux", "main.pdf"):
            (dst / f).unlink(missing_ok=True)
        cmds = [["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                 "main.tex"], ["bibtex", "main"],
                ["pdflatex", "-interaction=nonstopmode", "main.tex"],
                ["pdflatex", "-interaction=nonstopmode", "main.tex"]]
        for c in cmds:
            subprocess.run(c, cwd=dst, capture_output=True, check=True)
        log = (dst / "main.log").read_text(encoding="latin-1")
        pages = re.search(r"Pages:\s+(\d+)", subprocess.run(
            ["pdfinfo", str(dst / "main.pdf")], capture_output=True,
            text=True).stdout).group(1)
        return {"pages": int(pages), "overfull": log.count("Overfull"),
                "undefined": log.count("undefined"),
                "fidelity": check_docx_fidelity.check(dst / "main.pdf",
                                                      OUT_DOCX)}


# ---------------------------------------------------------------------------
# REPORT.md and citation_map.csv
# ---------------------------------------------------------------------------

def write_citation_map(info) -> None:
    with open(CITATION_MAP, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "in_text_parenthetical", "in_text_narrative",
                    "apa_entry", "crossref_log"])
        for r in info["ordered"]:
            w.writerow([r.key, "(" + Ref.text(r.paren) + ")",
                        Ref.text(r.narrative), Ref.text(r.full),
                        " | ".join(info["filled"][r.key])])


def write_report(info, checks, rendered, latex) -> None:
    L = []
    add = L.append
    add("# AIP DOCX build report\n")
    add("Generated by `scripts/make_docx.py`. Do not edit by hand; rerun "
        "the script.\n")
    add("Build: `.venv/bin/python scripts/make_docx.py --render`\n")
    add("## Checks\n")
    add("| # | Check | Result | Evidence |")
    add("|---|---|---|---|")
    for name, ok, detail in checks:
        n, _, title = name.partition(" ")
        add(f"| {n} | {title} | {'PASS' if ok else 'FAIL'} | "
            f"{detail.replace('|', '/')} |")
    if rendered:
        add(f"| 8 | LibreOffice PDF | "
            f"{'PASS' if not rendered['missing_headings'] else 'FAIL'} | "
            f"`soffice --headless --convert-to pdf` -> paper/aip/main.pdf, "
            f"{rendered['pages']} pages; pages rendered at 110 dpi in "
            f"paper/aip/pages/; located: {rendered['where']}; headings "
            "whose printed number differs from the reference number: "
            f"{rendered['missing_headings']} |")
    if latex:
        ok = (latex["pages"] == 17 and latex["overfull"] == 0
              and latex["undefined"] == 0)
        add(f"| 9 | LaTeX build unchanged | {'PASS' if ok else 'FAIL'} | "
            f"clean build of a copy of paper/tex: {latex['pages']} pages, "
            f"{latex['overfull']} Overfull, {latex['undefined']} "
            "undefined |")
    if latex:
        add("")
        add("## Check 11: DOCX against the LaTeX PDF\n")
        add("Made by `scripts/check_docx_fidelity.py` on the PDF of the "
            "fresh LaTeX build. Exemptions are listed in its docstring.\n")
        add("```")
        for name, ok, detail in latex["fidelity"]:
            add(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
        add("```\n")
        add("Negative control, commit 2d244aa (DOCX without the repository "
            "URL), same PDF. Recorded when the check was written:\n")
        add("```")
        add((AIP / "fidelity_negative_control.txt").read_text(
            encoding="utf-8").rstrip())
        add("```\n")
    add("")
    add("Check 10 compares the plain text of every non-empty DOCX "
        "paragraph, read back with python-docx, with the plain text of "
        "its LaTeX source, stripped by a separate regex function "
        "(`tex_plain`). The only substitutions allowed on the LaTeX side "
        "are those in the mapping table below: citations, section/table/"
        "figure/equation numbers, caption prefixes, heading renames, and "
        "inline math (both sides use the same `math_runs`).\n")

    add("## Build-made differences from paper/tex\n")
    add("| Source | LaTeX | DOCX |")
    add("|---|---|---|")
    for src, a, b in STRUCTURE_MAP:
        add(f"| {src} | `{a}` | {b} |")
    add("")

    add("## Section labels\n")
    add(f"`NUMBER_HEADINGS = {NUMBER_HEADINGS}` at the top of "
        "`scripts/make_docx.py`. With `False`, headings lose their numbers "
        "and every section reference prints the title in quotes.\n")
    add("| Label | LaTeX number | DOCX number | DOCX title |")
    add("|---|---|---|---|")
    for h in info["headings"]:
        lab = h["label"] or ""
        add(f"| {('`' + lab + '`') if lab else ''} | "
            f"{h.get('latex_num', '')} | {h['num']} | {h['title_docx']} |")
    add("")
    refs_used = sorted({lab for lab in info["ctx"].sections})
    add(f"Labels referenced in the text: {', '.join(refs_used)}.\n")

    add("## Abstract\n")
    words = sum(len(norm_space(tex_plain(p, info["ctx"])).split())
                for p in info["abstract_pars"])
    add(f"Structured abstract from paper/aip/abstract_aip.tex: {words} "
        "words including the five labels and the URL (limit 300). The "
        "LaTeX abstract has 245 words by `pdftotext | wc -w`.\n")
    add("Kept verbatim from the LaTeX abstract: 229,474 rows; 15 outer "
        "fits; 0.8135; by 0.0014; \"against the calibrated baselines\"; E1 "
        "in all three seeds; E2 lower in all three seeds; \"would not pass "
        "in any seed\"; slopes 0.34 to 0.40 against 1.01.\n")
    add(f"Keywords ({len(info['keywords'])}): "
        f"{'; '.join(info['keywords'])}.\n")

    add("## References\n")
    add("APA 7 entries are built from paper/tex/refs.bib. Crossref "
        "(api.crossref.org, cached in paper/aip/crossref_cache.json; "
        "refresh with `--refresh-crossref`) fills only missing volume, "
        "issue, pages/article number and DOI. Author names, years and "
        "titles are never changed. Full list: paper/aip/citation_map.csv.\n")
    add("| Key | Crossref result |")
    add("|---|---|")
    for r in info["ordered"]:
        log = "; ".join(info["filled"][r.key]) or "nothing missing"
        add(f"| {r.key} | {log} |")
    add("")
    add("Fields still empty (not found, left blank):\n")
    for key, e in sorted(info["bib"].items()):
        miss = []
        if "doi" not in e:
            miss.append("DOI")
        if e["type"] == "article" and "volume" not in e:
            miss.append("volume")
        if e["type"] == "article" and "number" not in e:
            miss.append("issue")
        if e["type"] in ("article", "inproceedings") and not (
                "pages" in e or "article_number" in e):
            miss.append("pages")
        if e["type"] == "inproceedings" and "volume" not in e:
            miss.append("proceedings volume")
        if miss:
            add(f"- {key}: {', '.join(miss)}")
    add("")
    add(title_table(info))
    add(italic_table(info))
    add(MANUAL_NOTES)
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")


def italic_table(info) -> str:
    """Italic runs of every reference, to check that no title is italic
    except a dataset title (APA 10.3, 10.4)."""
    rows = ["## Italic runs in references (review)\n",
            "| key | italic text in the entry | title italic |",
            "|---|---|---|"]
    for key in sorted(info["ordered"], key=lambda r: r.key):
        r = key
        title = ref_title(r.key, r.entry["title"])
        ital = [x[0] for x in r.full if len(x) == 2 and x[1]]
        t_ital = any(x == title for x in ital)
        rows.append(f"| {r.key} | {' ; '.join(ital) or '-'} | "
                    f"{'yes' if t_ital else 'no'} |")
    rows.append("")
    return "\n".join(rows)


def title_table(info) -> str:
    """Before and after of every reference title, for review."""
    rows = ["## Reference titles, before and after (APA sentence case)\n",
            "| key | refs.bib title | DOCX title | changed | note |",
            "|---|---|---|---|---|"]
    for key in sorted(info["bib"]):
        raw = unbrace(info["bib"][key]["title"])
        new = ref_title(key, info["bib"][key]["title"])
        note = "? kept, dataset name" if key in UNSURE_TITLE else ""
        rows.append(f"| {key} | {raw} | {new} | "
                    f"{'yes' if raw != new else 'no'} | {note} |")
    rows.append("")
    return "\n".join(rows)


MANUAL_NOTES = """## Open items and deviations (need the author)

- ORCID: left out. The template asks for an ORCID for every author; none
  was supplied. Add it after the name when available.
- Affiliation: the guidelines ask for a complete address with city, zip
  code and country. Only "Hanoi, Vietnam" is given; no street or zip code
  was added. The unit name "Faculty of Information Technology" was supplied
  by the author and is used as given.
- Caption punctuation: the guidelines write "Table 7: Caption. Source:
  Authors" and "Figure 1: Caption. Source: ..." (colon); the template file
  uses "Table 1." and "Figure 1." (full stop). The build follows the
  guidelines (colon). Both table and figure captions end with
  "Source: Authors." (full stop after Authors in both, for consistency).
- Equations: the guidelines prefer Word equations. The build tried Word
  OMML (scripts/latex_to_omml.py, pandoc 3.1.3, Times New Roman 10 pt) and
  checked it against the LaTeX render with LibreOffice 24.2.7 at 200 dpi.
  The OMML was rejected under the all-or-nothing rule, so no OMML is in the
  DOCX (m:oMath = 0). What the render showed: the absolute-value bars of
  equation (1) came out as the glyph "v", the script G of equation (2)
  came out as a missing-glyph box, and multi-letter names such as ECE, GECE,
  TP and NB were spaced out as single italic letters. These are LibreOffice
  results. Word may differ, but Word was not available to test.
  The nine equations are therefore PNG images rendered with matplotlib
  mathtext, fontset "stix" (a Times-compatible font), at 10 pt, 600 dpi
  (scripts/mathtext_equations.py). Each image sits in a paragraph with a
  centre tab, then a right tab and the number (n) as text. Images wider
  than 13.6 cm are left-aligned so that the number still fits. The mathtext
  translation keeps the symbols; it maps \\text, \\bigl/\\bigr, \\frac,
  \\ge and \\le to mathtext names. Equation (2) also uses \\mathcal G.
- Tables: total Word tables = 8 data tables; the equations are not tables.
  Check 3 counts the 8 data tables (those preceded by a "Table N:" caption).
  Table 5 keeps panels (a) and (b) in one Word table.
- Fonts: Normal in the template was Palatino Linotype (serif) over a Calibri
  theme; headings, captions and references were Arial. All of them, and
  the document defaults, are set to Times New Roman. Source code stays
  Courier New 10 pt (template style "Programovy kod").
- Article titles are in sentence case in the DOCX (APA 7). Seven titles
  changed case; the table below lists all 21 before and after. refs.bib is
  not touched. Words in PROTECTED keep their form. UCI2017 is marked "?":
  its dataset name is kept as written.
- Hébert-Johnson et al.: the bib key is HebertJohnson2017 but the entry year
  is 2018 (ICML 2018); the citation prints 2018.
- The UCI data set has no author; APA puts the title in the author
  position, so it is cited as (*CDC Diabetes Health Indicators*, 2017) and
  sorted under C.
- Acknowledgments: one sentence that names the AI-use statement, as the
  guidelines ask ("must also be mentioned" under Acknowledgments). The full
  statement stays under "Statement on the Use of Artificial Intelligence
  Tools".
- Author Contributions: the guidelines offer "The author confirms being the
  sole contributor of this work." for one author; the CRediT list supplied
  by the author is used instead.
- Algorithms are typeset in the template's source-code style (Courier New
  10 pt) with "Algorithm N:" above, as in the template.
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--render", action="store_true",
                    help="convert to PDF with LibreOffice, render pages, "
                    "and rebuild a copy of the LaTeX paper")
    ap.add_argument("--refresh-crossref", action="store_true")
    args = ap.parse_args()
    info = build(args.refresh_crossref)
    checks = run_checks(info)
    rendered = render(info) if args.render else None
    latex = latex_build_check() if args.render else None
    write_citation_map(info)
    write_report(info, checks, rendered, latex)
    failed = [c[0] for c in checks if not c[1]]
    if rendered and rendered["missing_headings"]:
        failed.append("8 headings")
    if latex and (latex["pages"], latex["overfull"],
                  latex["undefined"]) != (17, 0, 0):
        failed.append("9 latex")
    for name, ok, detail in checks:
        print(("PASS " if ok else "FAIL ") + name + ": " + detail[:300])
    if rendered:
        print("render:", rendered["pages"], "pages", rendered["where"],
              rendered["missing_headings"])
    if latex:
        print("latex:", {k: v for k, v in latex.items() if k != "fidelity"})
        fidelity = latex["fidelity"]
        check_docx_fidelity.report(fidelity)
        if not all(ok for _, ok, _ in fidelity):
            failed.append("11 fidelity")
    if failed:
        raise SystemExit(f"FAILED: {failed}")


if __name__ == "__main__":
    main()
