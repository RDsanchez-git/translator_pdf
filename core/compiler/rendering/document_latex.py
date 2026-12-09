"""Private development composition from prepared evidence and confirmed units.

No scientific admission, effect authority, compilation or product publication.
"""
import re
from hashlib import sha256
from math import isfinite
from typing import Literal
from urllib.parse import urlsplit

from core.chunking.document_preparation import PreparedDocument, prepare_document
from core.chunking.protected_unit import ContinuedUnit, ProtectedUnit, RestoredUnit, require, validate_text
from core.compiler.rendering.latex_text import LatexEscaper
from core.extraction.document_evidence import ObservedBlock, ObservedPage

# Restricted active math vocabulary, not a semantic parser or TeX sandbox.
_TOKEN = re.compile(r"\\(?:begin\{bmatrix\}|end\{bmatrix\}|[A-Za-z]+|[\\{};])|[A-Za-z0-9 {}_^()+\-=.,;<>\[\]|&]")
_COMMANDS = frozenset((r"\mathbb", r"\mathrm", r"\boldsymbol", r"\pmb", r"\pi",
                       r"\theta", r"\top", r"\perp", r"\cdot", r"\;"))
_DELIMITERS = {r"\{": r"\}", "(": ")", "[": "]", "|": "|"}
_LOCATOR = re.compile(r"/pages/[0-9]+/blocks/[0-9]+(?:/content/[0-9]+)?")
# Paper widths with 25 mm body margins; PDF big points, not TeX points.
_PAPER_WIDTH_MM = {"a4": 210, "letter": 215.9}
_AUXILIARY_LABELS = {"header": "Cabecera de origen: ", "footer": "Pie de origen: ",
                     "aside": "Anotación lateral de origen: "}
_PREAMBLE = r"""\pdfmapfile{=cm-super-t1.map}
\pdfmapfile{=cm-super-ts1.map}
\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[a4paper,margin=25mm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage[spanish,es-noshorthands,es-nodecimaldot,es-nolayout]{babel}
\usepackage[unicode,hidelinks]{hyperref}
\hypersetup{pdflang={es}}
\input{glyphtounicode.tex}
\pdfglyphtounicode{bracketleftbigg}{005B}
\pdfglyphtounicode{bracketrightbigg}{005D}
\pdfglyphtounicode{braceleftbigg}{007B}
\pdfglyphtounicode{bracerightbigg}{007D}
\pdfgentounicode=1
\DeclareUnicodeCharacter{03B8}{\ensuremath{\theta}}
\DeclareUnicodeCharacter{03C0}{\ensuremath{\pi}}
\DeclareUnicodeCharacter{03A6}{\ensuremath{\Phi}}
\DeclareUnicodeCharacter{2212}{\ensuremath{-}}
\setlength{\parindent}{0pt}
\setlength{\parskip}{.5\baselineskip}
\clubpenalty=10000
\widowpenalty=10000
\displaywidowpenalty=10000
\newenvironment{sourceauxiliary}
  {\list{}{\rightmargin\leftmargin
    \setlength{\topsep}{.25\baselineskip}
    \setlength{\partopsep}{0pt}
    \setlength{\parsep}{0pt}
    \setlength{\itemsep}{0pt}}\item\relax}
  {\endlist}
\pagestyle{plain}
\begin{document}
"""


def _math(value: str) -> str:
    validate_text(value, prose=False)
    require("^^" not in value and bool(value.strip()), "unsupported active math")
    tokens = _TOKEN.findall(value)
    require("".join(tokens) == value, "unsupported active math token")
    tokens = [token for token in tokens if token != " "]
    stack: list[str] = []
    # Track matrix cells; only one non-nested matrix may be active at a time.
    columns = 0
    width = 0
    cell = False
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token == "{":
            stack.append("}")
        elif token == "}":
            require(bool(stack) and stack[-1] == "}", "unbalanced math group")
            stack.pop()
        elif token == r"\left":
            require(i + 1 < len(tokens) and tokens[i + 1] in _DELIMITERS,
                    "unsupported left delimiter")
            i += 1
            stack.append("right:" + _DELIMITERS[tokens[i]])
        elif token == r"\right":
            require(i + 1 < len(tokens) and bool(stack)
                    and stack[-1] == "right:" + tokens[i + 1], "unbalanced math delimiter")
            i += 1
            stack.pop()
        elif token == r"\begin{bmatrix}":
            require(columns == 0, "nested matrix unsupported")
            stack.append("matrix")
            columns, width, cell = 1, 0, False
        elif token in ("&", r"\\", r"\end{bmatrix}"):
            require(bool(stack) and stack[-1] == "matrix" and cell, "invalid matrix cell")
            if token == "&":
                columns += 1
            else:
                require(width in (0, columns), "inconsistent matrix width")
                width = columns
                columns = 1
                if token == r"\end{bmatrix}":
                    stack.pop()
                    columns = 0
            cell = False
        else:
            require(not token.startswith("\\") or token in _COMMANDS, "unsupported active math command")
            if columns:
                cell = True
        i += 1
    require(not stack and columns == 0, "unbalanced active math")
    return r"\(" + value + r"\)"


def _url(value: str) -> str:
    # No TeX-active characters, percent expansion, credentials or local links.
    require(re.fullmatch(r"https?://[A-Za-z0-9.\-]+(?::[0-9]+)?(?:/[A-Za-z0-9/_.~+?=&\-]*)?", value)
            is not None, "unsupported literal URL")
    target = urlsplit(value)
    require(bool(target.hostname) and target.username is None and target.password is None,
            "unsupported literal URL")
    return r"\url{" + value + "}"


def _unit(unit: ProtectedUnit, restored: RestoredUnit, objective: str) -> str:
    require(re.fullmatch(r"[0-9a-f]{64}", objective) is not None
            and restored.unit_digest == unit.digest and restored.objective_digest == objective
            and restored.scientific_admission == "NOT_EVALUATED", "render identity/admission mismatch")
    expected = tuple(p for p in unit.pieces if p.kind != "text")
    actual = tuple(s for s in restored.spans if s.kind != "text")
    require(len(expected) == len(actual), "protected occurrence coverage mismatch")
    for index, (piece, span) in enumerate(zip(expected, actual, strict=True)):
        require(type(piece.occurrence) is int and piece.occurrence == index
                and type(span.occurrence) is int and span.occurrence == index
                and span.kind == piece.kind and span.locator == piece.selection.locator
                and span.text == piece.selection.adjudicated == piece.raw, "protected occurrence mismatch")
    require(any(s.kind == "text" and s.text.strip() for s in restored.spans), "missing translated prose")
    fragments: list[str] = []
    for span in restored.spans:
        if span.kind == "text":
            require(span.locator is None and span.occurrence is None, "unexpected prose provenance")
            validate_text(span.text, prose=True)
            fragments.append(LatexEscaper.escape(span.text))
        elif span.kind == "math":
            fragments.append(_math(span.text))
        elif span.kind == "subscript":
            validate_text(span.text, prose=True)
            fragments.append(r"\textsubscript{" + LatexEscaper.escape(span.text) + "}")
        elif span.kind == "link":
            fragments.append(_url(span.text))
        else:
            raise ValueError("unsupported restored kind")
    return "".join(fragments)


def _asset_options(block: ObservedBlock, page: ObservedPage, body_width_bp: float) -> str:
    """Use observed physical width, without claiming semantic bbox fidelity."""
    if block.bbox is None:
        return r"width=\linewidth,height=.32\textheight,keepaspectratio"
    require(len(block.bbox) == 4 and all(isfinite(v) for v in block.bbox),
            "invalid visual bbox")
    x0, y0, x1, y1 = block.bbox
    require(0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1, "invalid visual bbox")
    require(page.number == block.page_number and isfinite(page.width_pt)
            and isfinite(page.height_pt) and page.width_pt > 0 and page.height_pt > 0,
            "invalid visual page geometry")
    width = round(min((x1 - x0) * page.width_pt, body_width_bp), 6)
    require(width > 0, "visual width below rendering precision")
    return rf"width={width:.6f}bp,height=\textheight,keepaspectratio"


def render_document(document: PreparedDocument, restored: tuple[RestoredUnit, ...],
                    objectives: tuple[str, ...], *, paper: Literal["a4", "letter"] = "a4") -> str:
    """Compose an admitted, complete document; caller pins confirmed objectives.

    Reuse preparation invariants, without changing decisions or source findings.
    Stage the exact evidence JPEGs separately under assets/<sha256>.jpg.
    """
    require(paper in ("a4", "letter"), "unsupported paper")
    paper_option = "a4paper" if paper == "a4" else "letterpaper"
    body_width_bp = (_PAPER_WIDTH_MM[paper] - 50) * 72 / 25.4
    evidence = document.evidence
    require(document == prepare_document(
        evidence, source_sha256=evidence.source.sha256, native_sha256=evidence.native.sha256,
        reference_sha256=document.reference_sha256, decisions=tuple(b.decision for b in document.blocks),
        problems=document.problems, scientific_problems=document.scientific_problems),
        "prepared document differs")
    units = document.require_complete_units()
    require(len(units) == len(restored) == len(objectives)
            and len(set(objectives)) == len(objectives), "document objective coverage mismatch")
    rendered = {u.block_locator: _unit(u, r, o)
                for u, r, o in zip(units, restored, objectives, strict=True)}
    restorations = {u.block_locator: r for u, r in zip(units, restored, strict=True)}
    assets: dict[str, str] = {}
    for asset in evidence.assets:
        blob = asset.evidence
        require(sha256(blob.data).hexdigest() == blob.sha256
                and blob.data.startswith(b"\xff\xd8\xff") and blob.data.endswith(b"\xff\xd9"),
                "asset identity or JPEG envelope mismatch")
        assets[asset.path] = blob.sha256
    lines = [_PREAMBLE.replace("a4paper", paper_option)]
    group: str | None = None
    for prepared, block in zip(document.blocks, evidence.blocks, strict=True):
        require(_LOCATOR.fullmatch(block.locator) is not None and block.reported_anchor is None
                and (block.reported_continuation is not True or prepared.decision.action == "continue"),
                "unsupported locator/anchor/continuation")
        if block.parent is None and group is not None:
            lines.append(r"\end{samepage}")
            group = None
        require(block.parent == group, "noncontiguous document group")
        action = prepared.decision.action
        if action == "continue":
            # All member provenance is emitted at the paragraph leader.
            continue
        lines.append("% source " + block.locator)
        if isinstance(prepared.unit, ContinuedUnit):
            lines.extend("% source " + member for member in prepared.unit.members[1:])
        if action == "group":
            group = block.locator
            lines.append(r"\begin{samepage}")
        elif action == "translate":
            body = rendered[block.locator]
            if block.role in ("heading", "document_title"):
                level = block.reported_level
                if level is None:
                    raise ValueError("unsupported heading level")
                command = {1: r"\section*", 2: r"\subsection*", 3: r"\subsubsection*"}.get(level)
                if command is None:
                    raise ValueError("unsupported heading level")
                if block.role == "document_title":
                    lines.append(r"\begin{center}")
                else:
                    lines.append(command + "{" + body + "}")
                spans = restorations[block.locator].spans
                # A bookmark is navigation, not a new heading or an inferred hierarchy.
                if all(span.kind == "text" for span in spans) and all(
                    c.isalnum() or c in " .,:;!?¿¡()-–—" for span in spans for c in span.text
                ):
                    destination = "r5.heading" + block.locator.replace("/", ".")
                    bookmark = r"\pdfbookmark[0]{" + body + "}{" + destination + "}"
                else:
                    bookmark = None
                if block.role == "document_title":
                    anchor = r"\leavevmode" + bookmark if bookmark is not None else ""
                    if bookmark is None:
                        lines.append("% navigation: heading PDF string not supported")
                    lines.append(r"{\LARGE\bfseries " + anchor + body + r"\par}")
                    lines.append(r"\end{center}")
                else:
                    lines.append(bookmark if bookmark is not None else
                                 "% navigation: heading PDF string not supported")
            else:
                if block.role == "caption":
                    lines.append(r"{\small " + body + r"\par}")
                elif block.role == "footnote":
                    if group is None:
                        lines.append(r"\begin{sourceauxiliary}\footnotesize\textit{Nota de origen: }")
                    lines.append(r"{\footnotesize " + body + r"\par}")
                    if group is None:
                        lines.append(r"\end{sourceauxiliary}")
                elif block.role in _AUXILIARY_LABELS:
                    lines.append(r"\begin{sourceauxiliary}")
                    lines.append(r"{\footnotesize\textit{" + _AUXILIARY_LABELS[block.role]
                                 + "}" + body + r"\par}")
                    lines.append(r"\end{sourceauxiliary}")
                else:
                    lines.append(body + r"\par")
        elif action == "preserve":
            if block.role == "page_number":
                literal = "".join(s.text for s in block.spans)
                validate_text(literal, prose=True)
                lines.append(r"{\small Folio de origen: " + LatexEscaper.escape(literal) + r"\par}")
            else:
                if block.asset_path is None or block.asset_path not in assets:
                    raise ValueError("missing visual asset")
                if block.bbox is None:
                    lines.append("% visual scale: source bbox absent; development bound")
                options = _asset_options(block, evidence.pages[block.page_number - 1], body_width_bp)
                lines.append(r"\noindent\makebox[\linewidth][c]{\includegraphics[" + options + "]{assets/"
                             + assets[block.asset_path] + r".jpg}}\par")
        else:
            raise ValueError("unresolved composition block")
    if group is not None:
        lines.append(r"\end{samepage}")
    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"
