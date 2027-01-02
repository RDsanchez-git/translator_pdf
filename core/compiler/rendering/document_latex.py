"""Private development composition from prepared evidence and confirmed units.

No scientific admission, effect authority, compilation or product publication.
"""
import re
import unicodedata
from hashlib import sha256
from math import isfinite
from typing import Literal
from urllib.parse import urlsplit

from core.chunking import prose_math
from core.chunking.document_preparation import PreparedDocument, prepare_document, presentation_blocks, note_groups, running_margins
from core.chunking.protected_unit import (
    GREEK_VARIABLES, MATH_PATTERN, SUBSCRIPTS, SUPERSCRIPTS, ContinuedUnit, ProtectedUnit, RestoredUnit, require, validate_text,
    PROSE_EXPONENT, STYLE_BOUNDARIES, TEXT_STYLES, split_styles, validate_style_ranges, validate_visual_references,
)
from core.compiler.rendering.latex_text import LatexEscaper
from core.extraction.document_evidence import ObservedBlock, ObservedPage, image_suffix

# Restricted active math vocabulary, not a semantic parser or TeX sandbox.
_GREEK = {
    "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "varepsilon",
    "ζ": "zeta", "η": "eta", "θ": "theta", "ι": "iota", "κ": "kappa", "λ": "lambda",
    "μ": "mu", "ν": "nu", "ξ": "xi", "π": "pi", "ρ": "rho", "σ": "sigma", "τ": "tau",
    "υ": "upsilon", "φ": "varphi", "χ": "chi", "ψ": "psi", "ω": "omega",
    "Γ": "Gamma", "Δ": "Delta", "Θ": "Theta", "Λ": "Lambda", "Ξ": "Xi", "Π": "Pi",
    "Σ": "Sigma", "Υ": "Upsilon", "Φ": "Phi", "Ψ": "Psi", "Ω": "Omega",
}
_SYMBOLS = {
    **_GREEK, "≤": "leq", "≥": "geq", "≠": "neq", "≈": "approx", "±": "pm",
    "×": "times", "÷": "div", "−": "-", "∞": "infty", "∈": "in", "∉": "notin",
    "⊂": "subset", "⊆": "subseteq", "∪": "cup", "∩": "cap", "→": "to",
    "↔": "leftrightarrow", "⇒": "Rightarrow", "⇔": "Leftrightarrow",
    "⊥": "perp", "∂": "partial", "∇": "nabla",
}
# Environment names are complete tokens. Bare begin/end are never commands.
_MATRICES = ("matrix", "pmatrix", "bmatrix", "Bmatrix", "vmatrix", "Vmatrix")
_ENVIRONMENTS = (*_MATRICES, "cases", "aligned", "array")
_ENV = "(?:" + "|".join(_ENVIRONMENTS) + ")"
_TOKEN = re.compile(rf"[{GREEK_VARIABLES}{MATH_PATTERN}]|"
                    rf"\\(?:begin\{{array\}} *\{{(?: *[lcr]){{1,10}} *\}}|(?:begin|end)\{{{_ENV}\}}"
                    r"|[A-Za-z]+|[\\{};:])|[A-Za-z0-9 {}_^()*:?+/\-=.,;<>\[\]|&~]")
# Only the fixed symbol table is shared. Renderer macros and arbitrary
# command names supplied by the extractor are never imported into it.
_GREEK.update({"ς": "varsigma", "ϑ": "vartheta", "ϕ": "phi", "ϖ": "varpi",
               "ϝ": "digamma", "ϱ": "varrho", "ϵ": "epsilon", "ϰ": "varkappa"})
_SYMBOLS.update(_GREEK)
# Derived from G. Milde, unimathsymbols.txt (2011-11-08, LPPL 1.3+), filtered for pdfLaTeX.
_SYMBOLS.update({
    "¬": "neg", "϶": "backepsilon", "′": "prime", "‵": "backprime", "ℏ": "hslash", "ℑ": "Im",
    "ℓ": "ell", "℘": "wp", "ℜ": "Re", "℧": "mho", "Ⅎ": "Finv", "ℵ": "aleph", "ℶ": "beth",
    "ℷ": "gimel", "ℸ": "daleth", "←": "leftarrow", "↑": "uparrow", "↓": "downarrow",
    "↕": "updownarrow", "↖": "nwarrow", "↗": "nearrow", "↘": "searrow", "↙": "swarrow",
    "↚": "nleftarrow", "↛": "nrightarrow", "↞": "twoheadleftarrow", "↠": "twoheadrightarrow",
    "↢": "leftarrowtail", "↣": "rightarrowtail", "↦": "mapsto", "↩": "hookleftarrow",
    "↪": "hookrightarrow", "↫": "looparrowleft", "↬": "looparrowright",
    "↭": "leftrightsquigarrow", "↮": "nleftrightarrow", "↰": "Lsh", "↱": "Rsh",
    "↶": "curvearrowleft", "↷": "curvearrowright", "↺": "circlearrowleft",
    "↻": "circlearrowright", "↼": "leftharpoonup", "↽": "leftharpoondown", "↾": "upharpoonright",
    "↿": "upharpoonleft", "⇀": "rightharpoonup", "⇁": "rightharpoondown",
    "⇂": "downharpoonright", "⇃": "downharpoonleft", "⇄": "rightleftarrows",
    "⇆": "leftrightarrows", "⇇": "leftleftarrows", "⇈": "upuparrows", "⇉": "rightrightarrows",
    "⇊": "downdownarrows", "⇋": "leftrightharpoons", "⇌": "rightleftharpoons", "⇍": "nLeftarrow",
    "⇎": "nLeftrightarrow", "⇏": "nRightarrow", "⇐": "Leftarrow", "⇑": "Uparrow",
    "⇓": "Downarrow", "⇕": "Updownarrow", "⇚": "Lleftarrow", "⇛": "Rrightarrow",
    "⇝": "rightsquigarrow", "⇠": "dashleftarrow", "⇢": "dashrightarrow", "∀": "forall",
    "∁": "complement", "∃": "exists", "∄": "nexists", "∅": "varnothing", "∋": "ni", "∏": "prod",
    "∐": "coprod", "∑": "sum", "∓": "mp", "∔": "dotplus", "∕": "slash", "∖": "smallsetminus",
    "∗": "ast", "∘": "circ", "∙": "bullet", "√": "surd", "∝": "propto", "∠": "angle",
    "∡": "measuredangle", "∢": "sphericalangle", "∣": "mid", "∤": "nmid", "∥": "parallel",
    "∦": "nparallel", "∧": "wedge", "∨": "vee", "∫": "int", "∬": "iint", "∭": "iiint",
    "∮": "oint", "∴": "therefore", "∵": "because", "∼": "sim", "∽": "backsim", "≀": "wr",
    "≁": "nsim", "≂": "eqsim", "≃": "simeq", "≅": "cong", "≇": "ncong", "≊": "approxeq",
    "≍": "asymp", "≎": "Bumpeq", "≏": "bumpeq", "≐": "doteq", "≑": "Doteq", "≒": "fallingdotseq",
    "≓": "risingdotseq", "≖": "eqcirc", "≗": "circeq", "≜": "triangleq", "≡": "equiv",
    "≦": "leqq", "≧": "geqq", "≨": "lneqq", "≩": "gneqq", "≪": "ll", "≫": "gg", "≬": "between",
    "≮": "nless", "≯": "ngtr", "≰": "nleq", "≱": "ngeq", "≲": "lesssim", "≳": "gtrsim",
    "≶": "lessgtr", "≷": "gtrless", "≺": "prec", "≻": "succ", "≼": "preccurlyeq",
    "≽": "succcurlyeq", "≾": "precsim", "≿": "succsim", "⊀": "nprec", "⊁": "nsucc",
    "⊃": "supset", "⊇": "supseteq", "⊈": "nsubseteq", "⊉": "nsupseteq", "⊊": "subsetneq",
    "⊋": "supsetneq", "⊎": "uplus", "⊏": "sqsubset", "⊐": "sqsupset", "⊑": "sqsubseteq",
    "⊒": "sqsupseteq", "⊓": "sqcap", "⊔": "sqcup", "⊕": "oplus", "⊖": "ominus", "⊗": "otimes",
    "⊘": "oslash", "⊙": "odot", "⊚": "circledcirc", "⊛": "circledast", "⊝": "circleddash",
    "⊞": "boxplus", "⊟": "boxminus", "⊠": "boxtimes", "⊡": "boxdot", "⊢": "vdash", "⊣": "dashv",
    "⊤": "top", "⊧": "models", "⊨": "vDash", "⊩": "Vdash", "⊪": "Vvdash", "⊬": "nvdash",
    "⊭": "nvDash", "⊮": "nVdash", "⊯": "nVDash", "⊲": "vartriangleleft", "⊳": "vartriangleright",
    "⊴": "trianglelefteq", "⊵": "trianglerighteq", "⊸": "multimap", "⊺": "intercal",
    "⊻": "veebar", "⊼": "barwedge", "⋀": "bigwedge", "⋁": "bigvee", "⋂": "bigcap", "⋃": "bigcup",
    "⋄": "diamond", "⋅": "cdot", "⋆": "star", "⋇": "divideontimes", "⋈": "bowtie", "⋉": "ltimes",
    "⋊": "rtimes", "⋋": "leftthreetimes", "⋌": "rightthreetimes", "⋍": "backsimeq",
    "⋎": "curlyvee", "⋏": "curlywedge", "⋐": "Subset", "⋑": "Supset", "⋒": "Cap", "⋓": "Cup",
    "⋔": "pitchfork", "⋖": "lessdot", "⋗": "gtrdot", "⋘": "lll", "⋙": "ggg", "⋚": "lesseqgtr",
    "⋛": "gtreqless", "⋞": "curlyeqprec", "⋟": "curlyeqsucc", "⋠": "npreceq", "⋡": "nsucceq",
    "⋦": "lnsim", "⋧": "gnsim", "⋨": "precnsim", "⋩": "succnsim", "⋪": "ntriangleleft",
    "⋫": "ntriangleright", "⋬": "ntrianglelefteq", "⋭": "ntrianglerighteq", "⋮": "vdots",
    "⋯": "cdots", "⋱": "ddots", "⌈": "lceil", "⌉": "rceil", "⌊": "lfloor", "⌋": "rfloor",
    "⌜": "ulcorner", "⌝": "urcorner", "⌞": "llcorner", "⌟": "lrcorner", "⌢": "frown",
    "⌣": "smile", "△": "bigtriangleup", "▷": "rhd", "▸": "blacktriangleright",
    "▽": "bigtriangledown", "▾": "blacktriangledown", "◁": "lhd", "◂": "blacktriangleleft",
    "◇": "Diamond", "◊": "lozenge", "◻": "square", "◼": "blacksquare", "♭": "flat",
    "♮": "natural", "♯": "sharp", "⟂": "perp", "⟨": "langle", "⟩": "rangle", "⟮": "lgroup",
    "⟯": "rgroup", "⟵": "longleftarrow", "⟶": "longrightarrow", "⟷": "longleftrightarrow",
    "⟸": "Longleftarrow", "⟹": "Longrightarrow", "⟺": "Longleftrightarrow", "⟼": "longmapsto",
    "⧫": "blacklozenge", "⧵": "setminus", "⨀": "bigodot", "⨁": "bigoplus", "⨂": "bigotimes",
    "⨄": "biguplus", "⨆": "bigsqcup", "⨌": "iiiint", "⨝": "Join", "⨿": "amalg",
    "⩞": "doublebarwedge", "⩽": "leqslant", "⩾": "geqslant", "⪅": "lessapprox", "⪆": "gtrapprox",
    "⪇": "lneq", "⪈": "gneq", "⪉": "lnapprox", "⪊": "gnapprox", "⪋": "lesseqqgtr",
    "⪌": "gtreqqless", "⪕": "eqslantless", "⪖": "eqslantgtr", "⪯": "preceq", "⪰": "succeq",
    "⪷": "precapprox", "⪸": "succapprox", "⪹": "precnapprox", "⪺": "succnapprox",
    "⫅": "subseteqq", "⫆": "supseteqq", "⫋": "subsetneqq", "⫌": "supsetneqq",
})
_ALPHABETS = {
    "BOLD": "mathbf", "ITALIC": "mathit", "BOLD ITALIC": "tradBI",
    "SANS-SERIF": "mathsf", "SANS-SERIF BOLD": "tradSB",
    "SANS-SERIF ITALIC": "tradSI", "MONOSPACE": "mathtt",
    "FRAKTUR": "mathfrak", "BOLD FRAKTUR": "tradBF",
    "BOLD SCRIPT": "tradBC", "SCRIPT": "mathcal", "DOUBLE-STRUCK": "mathbb",
}


def _alphabet(char: str) -> str:
    # Only explicit font decompositions. Never normalize the surrounding prose.
    parts = unicodedata.decomposition(char).split()
    require(len(parts) == 2 and parts[0] == "<font>", "unsupported mathematical symbol")
    base = chr(int(parts[1], 16))
    style = unicodedata.name(char).removeprefix("MATHEMATICAL ").replace("BLACK-LETTER", "FRAKTUR")
    if char == "ℎ":  # Planck constant, the reserved slot in mathematical italic.
        style = "ITALIC"
    style = re.split(" CAPITAL | SMALL | DIGIT | (?:EPSILON|THETA|KAPPA|PHI|RHO|PI) SYMBOL", style)[0]
    if base in _GREEK:
        greek = _GREEK[base]
        if base.isupper() and style == "BOLD":
            return rf"\boldsymbol{{\{greek}}}"
        if style in ("ITALIC", "BOLD ITALIC"):
            macro = ("var" if base.isupper() else "") + greek
            return rf"\boldsymbol{{\{macro}}}" if style == "BOLD ITALIC" else rf"{{\{macro}}}"
    command = _ALPHABETS.get(style)
    require(command is not None and base.isascii() and base.isalnum()
            and (command not in ("mathbb", "mathcal", "tradBC") or base.isupper()),
            "unsupported mathematical alphabet")
    return f"\\{command}{{{base}}}"


_DELIMITERS = {
    r"\{": r"\}", "(": ")", "[": "]", "|": "|",
    r"\langle": r"\rangle", r"\lceil": r"\rceil", r"\lfloor": r"\rfloor",
    r"\lvert": r"\rvert", r"\lVert": r"\rVert", r"\vert": r"\vert", r"\Vert": r"\Vert",
}
_LOCATOR = re.compile(r"/pages/[0-9]+/blocks/([0-9]+)((?:/content/[0-9]+)*)")
# Native article/geometry sizes, in mm before orientation is applied.
_PAPER_DIMENSIONS_MM = {
    "a4": (210, 297), "a5": (148, 210), "b5": (176, 250),
    "letter": (215.9, 279.4), "legal": (215.9, 355.6), "executive": (184.15, 266.7),
}
Paper = Literal["a4", "a5", "b5", "letter", "legal", "executive"] | tuple[float, float]
DocumentClass = Literal["article", "book"]
Orientation = Literal["portrait", "landscape"]
Navigation = Literal["flat", "hierarchical"]
Margins = int | tuple[int, int, int, int]
PageStyle = Literal["plain", "empty", "header-number"]
PageNumbering = Literal["arabic", "roman", "Roman"]
CaptionAlignment = Literal["normal", "center", "left"]
CaptionSize = Literal["small", "footnotesize", "normalsize"]
_PAGE_STYLES = {"plain": "plain", "empty": "empty", "header-number": "myheadings"}
_CAPTION_ALIGNMENTS = {"normal": "", "center": r"\centering", "left": r"\raggedright"}
_AUXILIARY_LABELS = {"header": "Cabecera de origen: ", "aside": "Anotación lateral de origen: "}
_PREAMBLE = r"""\pdfmapfile{=cm-super-t1.map}
\pdfmapfile{=cm-super-ts1.map}
\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[a4paper,margin=25mm]{geometry}
\usepackage{amsmath,amssymb}
\DeclareMathAlphabet{\tradBC}{OMS}{cmsy}{b}{n}
\DeclareMathAlphabet{\tradBI}{OT1}{cmr}{bx}{it}
\DeclareMathAlphabet{\tradSB}{OT1}{cmss}{bx}{n}
\DeclareMathAlphabet{\tradSI}{OT1}{cmss}{m}{sl}
\DeclareMathAlphabet{\tradBF}{U}{euf}{b}{n}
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
\newcommand{\tradSymbol}[2]{\leavevmode\pdfliteral direct{/Span << /ActualText <FEFF#1> >> BDC}#2\pdfliteral direct{EMC}}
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
% Reserve space at the bottom even on a short final page. No note mark or counter.
% Last-resort break for an unsplittable visual as tall as the page body.
% Keep infinite stretch OUT of the page builder. Fill only at output time.
\skip\footins=10pt plus 2pt minus 2pt
\let\tradSourceRule\footnoterule
\renewcommand{\footnoterule}{\vskip 0pt plus 1fill\tradSourceRule}
\newenvironment{sourcefooter}
  {\par\penalty9999\insert\footins\bgroup
    \normalfont\footnotesize\hsize=\columnwidth
    \parskip=0pt\parindent=0pt\raggedright
    \splittopskip=\footnotesep\splitmaxdepth=\dp\strutbox
    \floatingpenalty=10000\relax}
  {\par\egroup}
\newdimen\tradTrim
\newbox\sourcegroupbox
\newenvironment{sourcegroup}[1]
  {\par\def\sourcegrouplocator{#1}\setbox\sourcegroupbox=\vbox\bgroup\hsize=\linewidth}
  {\par\egroup
    \ifdim\dimexpr\ht\sourcegroupbox+\dp\sourcegroupbox\relax>\textheight
      \PackageWarningNoLine{sourcegroup}{Group \sourcegrouplocator\space exceeds page body; allowing breaks}%
      \unvbox\sourcegroupbox
    \else
      \penalty0\box\sourcegroupbox
    \fi}
\pagestyle{plain}
\begin{document}
"""


_SCRIPT_RUN = re.compile(rf"[{SUBSCRIPTS}]+|[{SUPERSCRIPTS}]+")
_ARGUMENTS = {
    **dict.fromkeys(r"\frac \dfrac \tfrac \binom \overset \underset".split(), 2),
    **dict.fromkeys(r"\sqrt \hat \widehat \bar \vec \dot \ddot \tilde \widetilde \overline \underline \mathbf \mathcal \mathit \mathsf \mathfrak".split(), 1),
}
_SYMBOL_COMMANDS = frozenset("\\" + name for name in _SYMBOLS.values() if name != "-")
_SINGLE = {r"\mathbb", r"\mathrm", r"\boldsymbol", r"\pmb"}
_COMMANDS = _SYMBOL_COMMANDS | _SINGLE | _ARGUMENTS.keys() | {
    r"\lvert", r"\rvert", r"\lVert", r"\rVert", r"\vert", r"\Vert",
    r"\;", r"\:", r"\colon", r"\{", r"\}", r"\ldots", r"\dots", r"\hbar", r"\le", r"\ge", r"\ne",
    r"\sin", r"\cos", r"\tan", r"\log", r"\ln", r"\exp", r"\lim", r"\max", r"\min",
    r"\sup", r"\inf", r"\det", r"\gcd",
}


def _script_group(match: re.Match[str]) -> str:
    # Decompose only the explicit script alphabet, never normalize the source.
    marker = "_" if match[0][0] in SUBSCRIPTS else "^"
    return marker + "{" + "".join(chr(int(unicodedata.decomposition(c).split()[1], 16))
                                   for c in match[0]) + "}"


def _check_arguments(tokens: list[str], groups: dict[int, int]) -> None:
    # Associate scripts with the end of the preceding atom. Visit nested
    # arguments too, including commands inside a grouped exponent.
    after_script: dict[int, str] = {}
    for i, token in enumerate(tokens):
        if token in ("_", "^"):
            previous = after_script.get(i, "")
            require(i > 0 and tokens[i - 1] not in ("{", "&", r"\\", "~", r"\quad")
                    and not tokens[i - 1].startswith(r"\begin{")
                    and token not in previous and i + 1 < len(tokens), "invalid math script")
            arg = tokens[i + 1]
            require(arg not in _ARGUMENTS and arg not in _SINGLE and (arg in _COMMANDS or len(arg) == 1
                    and arg not in "_^}&~"), "invalid math script argument")
            end = groups.get(i + 1, i + 1)
            require(arg != "{" or end > i + 2, "empty math script")
            after_script[end + 1] = previous + token
        j = i + 1
        if token in _SINGLE:
            # Preserve the legacy unbraced single atom (e.g. \pmb x).
            require(j < len(tokens) and (tokens[j] in _SYMBOL_COMMANDS or
                    len(tokens[j]) == 1 and tokens[j] not in "}&_^~")
                    and groups.get(j) != j + 1, "missing or empty math argument")
        if token == r"\sqrt" and tokens[j:j + 1] == ["["]:
            j += 1
            start = j
            while j < len(tokens) and tokens[j].isascii() and tokens[j].isalnum():
                j += 1
            require(j > start and tokens[j:j + 1] == ["]"], "invalid root index")
            j += 1
        for _ in range(_ARGUMENTS.get(token, 0)):
            require(j in groups and groups[j] > j + 1, "missing or empty math argument")
            if token == r"\mathcal":
                require(all("A" <= c <= "Z" for c in tokens[j + 1:groups[j]]),
                        "unsupported calligraphic alphabet")
            j = groups[j] + 1


def _math(value: str) -> str:
    validate_text(value, prose=False)
    require(len(value) <= 8192, "math length limit exceeded")
    require("^^" not in value and bool(value.strip()), "unsupported active math")
    value = _SCRIPT_RUN.sub(_script_group, value)
    tokens = _TOKEN.findall(value)
    require("".join(tokens) == value, "unsupported active math token")
    tokens = [token for token in tokens if token != " "]
    groups: dict[int, int] = {}
    openings: list[int] = []
    stack: list[str] = []
    # A single non-nested alignment. Separators must occur at cell depth.
    environment = ""
    columns = width = rows = 0
    cell = False
    i = 0
    while i < len(tokens):
        token = tokens[i]
        require(len(stack) <= 64, "math depth limit exceeded")
        if token in ("~", r"\quad"):
            # A spacing token is whitespace, never an atom or the entire content of a group/cell.
            previous = tokens[i - 1] if i else ""
            while i + 1 < len(tokens) and tokens[i + 1] in ("~", r"\quad"):
                i += 1
            following = tokens[i + 1] if i + 1 < len(tokens) else ""
            require(not ((previous in ("", "{", "&", r"\\") or previous.startswith(r"\begin{"))
                         and (following in ("", "}", "&", r"\\") or following.startswith(r"\end{"))),
                    "empty math with spacing")
        elif token == "{":
            openings.append(i)
            stack.append("}")
        elif token == "}":
            require(bool(stack) and stack[-1] == "}", "unbalanced math group")
            groups[openings.pop()] = i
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
        elif token.startswith(r"\begin{"):
            require(not environment, "nested matrix unsupported")
            environment, _, spec = token.removeprefix(r"\begin{").partition("}")
            # The lexer permits only literal l/c/r columns, never TeX preamble code.
            require(environment != "array" or bool(spec), "invalid array columns")
            width = 2 if environment == "cases" else 0
            if spec:
                width = len(spec.strip()[1:-1].replace(" ", ""))
            require(environment != "aligned" or tokens[i + 1:i + 2] != ["["],
                    "optional alignment position unsupported")
            stack.append("matrix")
            columns, rows, cell = 1, 1, False
        elif token in ("&", r"\\") or token.startswith(r"\end{"):
            require(bool(stack) and stack[-1] == "matrix" and cell, "invalid matrix cell")
            if token == "&":
                columns += 1
                require(columns <= 10, "matrix column limit exceeded")
            else:
                require(width in (0, columns), "inconsistent matrix width")
                require(environment != "aligned" or columns % 2 == 0, "incomplete alignment pair")
                width = columns
                if token == r"\\":
                    rows += 1
                    require(rows <= 64, "matrix row limit exceeded")
                    require(tokens[i + 1:i + 2] != ["["], "optional row spacing unsupported")
                    columns = 1
                else:
                    require(token == r"\end{" + environment + "}", "mismatched math environment")
                    stack.pop()
                    environment = ""
                    columns = 0
            cell = False
        else:
            require(not token.startswith("\\") or token in _COMMANDS, "unsupported active math command")
            if columns:
                cell = True
        i += 1
    require(not stack and columns == 0, "unbalanced active math")
    _check_arguments(tokens, groups)
    # Tokenize before substitution so a stray backslash cannot introduce a command.
    def symbol(match: re.Match[str]) -> str:
        name = _SYMBOLS.get(match[0])
        if name is None:
            return _alphabet(match[0])
        if name == "-":
            return name
        following = value[match.end():match.end() + 1]
        return "\\" + name + (" " if following.isascii() and following.isalpha() else "")

    # Fixed math-mode expansion of LaTeX's tie. Never pass active input to TeX.
    body = re.sub(rf"[{GREEK_VARIABLES}{MATH_PATTERN}]", symbol, value)
    return r"\(" + body.replace("~", r"\nobreak\ ") + r"\)"


def _url(value: str) -> str:
    # No TeX-active characters, percent expansion, credentials or local links.
    require(re.fullmatch(r"https?://[A-Za-z0-9.\-]+(?::[0-9]+)?(?:/[A-Za-z0-9/_.~+?=&\-]*)?", value)
            is not None, "unsupported literal URL")
    target = urlsplit(value)
    require(bool(target.hostname) and target.username is None and target.password is None,
            "unsupported literal URL")
    return r"\url{" + value + "}"


def _display_text(unit: ProtectedUnit, restored: RestoredUnit) -> dict[int, str]:
    """Presentation only. Leave original responses, quality inputs and math untouched."""
    source = "".join(p.raw for p in unit.pieces)
    target = "".join(s.text for s in restored.spans)
    following = {p.occurrence: unit.pieces[i+1].raw.lstrip() if i+1 < len(unit.pieces) else ""
                 for i, p in enumerate(unit.pieces) if p.kind == "math"}
    changes: dict[int, str] = {}
    closings = sum(s.text.startswith(")") and s.kind == "text" for s in restored.spans)
    for i, s in enumerate(restored.spans):
        if s.kind != "text" or not i:
            continue
        previous = restored.spans[i-1]
        if (previous.kind == "style_open" and i+1 < len(restored.spans)
                and restored.spans[i+1].kind == "style_close" and "*" not in source):
            match = re.fullmatch(r"(\*{1,2})([^*]+)\1", s.text)
            if match and match[2].strip():
                changes[i] = match[2]
        if previous.kind != "math":
            continue
        suffix = following[previous.occurrence]
        mark = previous.text.rstrip()[-1:]
        if (mark in (".", ",", ";") and s.text.startswith(mark)
                and (len(s.text) == 1 or s.text[1].isspace())
                and not suffix.startswith(mark) and not previous.text.rstrip().endswith(mark*2)
                and (not suffix or suffix[0].isalpha())):
            changes[i] = s.text[1:]
        elif (previous.text.rstrip().endswith(";") and re.match(r"^[,;]\s", s.text)
                and suffix and suffix[0].isalpha()):
            changes[i] = s.text[1:]
        elif (closings == 1 and previous.text.rstrip().endswith(")") and previous.text.count(")") == previous.text.count("(")+1
              and s.text.startswith(")") and not suffix.startswith(")") and source.count("(") == source.count(")")
              and target.count(")") == target.count("(")+1):
            changes[i] = s.text[1:]
    return changes


def _unit(unit: ProtectedUnit, restored: RestoredUnit, objective: str, prose: dict[str, tuple[str, ...]],
          inline: dict[str, tuple[int, str]] | None = None, terminals: dict[str, str] | None = None) -> str:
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
    for span in restored.spans:
        if span.kind == "text":
            require(span.locator is None and span.occurrence is None, "unexpected prose provenance")
    validate_style_ranges(restored.spans)
    validate_visual_references(unit, restored.spans)
    parts: list[str] = []
    changes = _display_text(unit, restored)
    for i, span in enumerate(restored.spans):
        if i in changes:
            parts.append(LatexEscaper.escape(changes[i]))
        elif inline and span.kind == "math" and span.locator in inline:
            width, filename = inline[span.locator]
            parts.append(r"\raisebox{-.2ex}{\includegraphics[width=" + f"{width/1000:.3f}" +
                         "bp]{assets/" + filename + "}}")
            mark = (terminals or {}).get(span.locator)
            following = restored.spans[i+1] if i+1 < len(restored.spans) else None
            if mark and not (following and following.kind == "text" and following.text.startswith(mark)):
                parts.append(mark)
        else:
            parts.append(_fragment(span.kind, span.text, prose_math=span.locator in prose,
                                   styles=prose.get(span.locator or "", ())))
    return "".join(parts)


def _inline_math(text: str) -> str:
    if not prose_math.structured(text):
        return PROSE_EXPONENT.sub(r"^{\1}", text)
    tree = prose_math.parse(text)
    # Rewrite only grammar-owned tokens. Keep spacing and original operand order.
    edits: list[tuple[int, int, str]] = []
    for node in tree.iter_subtrees():
        lo, hi = node.meta.start_pos, node.meta.end_pos
        if node.data == "scripts" and sum(getattr(child, "data", None) == "sub"
                                          for child in node.children) > 1:
            # Separate script slots preserve order without inferring a nested index.
            for child in node.children[1:]:
                pos = child.meta.start_pos
                edits.append((pos, pos + 1, "{}" + text[pos]))
        elif node.data in ("sub", "sup") and hi - lo > 2:
            edits.extend(((lo + 1, lo + 1, "{"), (hi, hi, "}")))
        elif node.data == "call":
            name = str(node.children[0])
            if name == "sqrt":
                require(len(node.children) == 2, "invalid root arity")
                edits.extend(((lo, lo + 5, r"\sqrt{"), (hi - 1, hi, "}")))
            elif len(name) > 1:
                edits.append((lo, lo, "\\"))
        elif node.data == "matrix":
            edits.extend(((lo, lo + 1, r"\begin{bmatrix}"), (hi - 1, hi, r"\end{bmatrix}")))
            depth = 0
            for i in range(lo + 1, hi - 1):
                ch = text[i]
                depth += int(ch == "(") - int(ch == ")")
                if not depth and ch in ",;":
                    edits.append((i, i + 1, "&" if ch == "," else r"\\"))
    for start, end, value in sorted(edits, reverse=True):
        text = text[:start] + value + text[end:]
    return text.replace("·", r"\cdot ").replace("|", r"\mid ")


_CONNECTOR = re.compile(r"\{\s*\\mathrm\s*\{\s*~\s*(a\s*n\s*d|o\s*r)\s*~\s*\}\s*\}")


def _math_connector(text: str, original: str) -> str:
    """Only a spaced prose conjunction between two complete top-level equalities."""
    match = _CONNECTOR.search(text)
    if not match or _CONNECTOR.search(text, match.end()):
        return original
    left, right = text[:match.start()].strip(), text[match.end():].strip()
    for side in (left, right):
        if any(t in side for t in (r"\begin", r"\left", r"\right", r"\text", r"\operatorname")):
            return original
        depth = equal = 0
        for c in side:
            if c in "{([":
                depth += 1
            elif c in "})]":
                depth -= 1
            elif c == "=" and depth == 0:
                equal += 1
            if depth < 0:
                return original
        if depth or equal != 1 or side.startswith("=") or side.endswith("="):
            return original
    word = " y " if match[1].startswith("a") else " o "
    from core.chunking.protected_unit import ProtectedUnitError
    try:
        return _math(left) + word + _math(right)
    except ProtectedUnitError:
        return original


def _style_commands(styles: frozenset[str]) -> list[str]:
    return [cmd for name, cmd in (("bold", r"\textbf"), ("italic", r"\textit"),
                                  ("emphasis", r"\emph"), ("underline", r"\underline"))
            if name in styles]


def _script_text(kind: str, escaped: str, styles: tuple[str, ...]) -> str:
    position, decorations = split_styles(styles)
    require(position == kind, "script metadata differs")
    command = r"\textsubscript" if kind == "subscript" else r"\textsuperscript"
    result = command + "{" + escaped + "}"
    for wrapper in reversed(_style_commands(decorations)):
        result = wrapper + "{" + result + "}"
    return result


def _fragment(kind: str, text: str, *, prose_math: bool = False, styles: tuple[str, ...] = ()) -> str:
    if kind in STYLE_BOUNDARIES:
        require(bool(styles) and set(styles) <= TEXT_STYLES and not text, "invalid style metadata")
        commands = _style_commands(frozenset(styles))
        return "".join(cmd + "{" for cmd in commands) if kind == "style_open" else "}" * len(commands)
    if kind == "math":
        # Validate the full protected occurrence before any presentation-only split.
        rendered = _math(_inline_math(text) if prose_math else text)
        # Preserve the original code point for copying isolated math, never raw TeX.
        if len(text) == 1 and not text.isascii():
            return r"\tradSymbol{" + text.encode("utf-16-be").hex() + "}{" + rendered + "}"
        return rendered if prose_math else _math_connector(text, rendered)
    if kind == "link":
        return _url(text)
    if kind == "literal" and text in ("{", "}"):
        return LatexEscaper.escape(text)
    validate_text(text, prose=True)
    if kind in ("subscript", "superscript"):
        escaped = _REFERENCE_SYMBOL.sub(lambda m: _fragment("math", m[0]), LatexEscaper.escape(text))
        return _script_text(kind, escaped, styles)
    if kind == "literal":
        if "′" in text:
            return LatexEscaper.escape(text).replace("′", _fragment("math", "′"))
        return LatexEscaper.escape(text).replace("²", r"\({}^{2}\)").replace("³", r"\({}^{3}\)")
    require(kind == "text", "unsupported restored kind")
    return LatexEscaper.escape(text)


def _page_configuration(paper: Paper, orientation: Orientation, font_size: int,
                        margin_mm: Margins, *, binding_mm: int = 0,
                        two_sided: bool = False) -> tuple[str, str, float]:
    """Return closed native options and the effective line width in PDF points."""
    require(orientation in ("portrait", "landscape"), "unsupported orientation")
    require(type(font_size) is int and font_size in (10, 11, 12), "unsupported font size")
    require(type(binding_mm) is int and 0 <= binding_mm <= 20, "unsupported binding margin")
    require(type(two_sided) is bool, "unsupported sidedness")
    if isinstance(margin_mm, int):
        margins = (margin_mm,) * 4
    else:
        require(isinstance(margin_mm, tuple) and len(margin_mm) == 4, "unsupported margin")
        margins = margin_mm
    require(all(type(v) is int and 15 <= v <= 40 for v in margins), "unsupported margin")
    left, right, top, bottom = margins
    class_options = f"{font_size}pt"
    if isinstance(paper, str):
        require(paper in _PAPER_DIMENSIONS_MM, "unsupported paper")
        width, height = _PAPER_DIMENSIONS_MM[paper]
        class_options += "," + paper + "paper"
        geometry_options = paper + "paper"
        if orientation == "landscape":
            class_options += ",landscape"
            geometry_options += ",landscape"
            width, height = height, width
    else:
        require(isinstance(paper, tuple) and len(paper) == 2, "unsupported paper")
        width, height = paper
        require(all(type(v) in (int, float) and 100 <= v <= 1500
                    and isfinite(v) and round(v, 6) == v for v in (width, height))
                and width <= height, "unsupported paper dimensions")
        if orientation == "landscape":
            width, height = height, width
        geometry_options = f"paperwidth={width:.6f}mm,paperheight={height:.6f}mm"
    body_width_mm = width - left - right - binding_mm
    require(min(body_width_mm, height - top - bottom) >= 70, "insufficient page body")
    if left == right == top == bottom:
        geometry_options += f",margin={left}mm"
    else:
        geometry_options += f",left={left}mm,right={right}mm,top={top}mm,bottom={bottom}mm"
    if binding_mm:
        geometry_options += f",bindingoffset={binding_mm}mm"
    if two_sided:
        class_options += ",twoside"
        geometry_options += ",twoside"
    return class_options, geometry_options, body_width_mm * 72 / 25.4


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


def resolve_presentation(
    paper: Paper, orientation: Orientation, font_size: int, margin_mm: Margins,
    navigation: Navigation, binding_mm: int, two_sided: bool, page_style: PageStyle,
    page_numbering: PageNumbering, caption_alignment: CaptionAlignment, caption_size: CaptionSize,
    document_class: DocumentClass = "article",
) -> tuple[str, str, float]:
    require(document_class in ("article", "book"), "unsupported document class")
    require(navigation in ("flat", "hierarchical"), "unsupported navigation")
    require(page_style in ("plain", "empty", "header-number"), "unsupported page style")
    require(page_numbering in ("arabic", "roman", "Roman"), "unsupported page numbering")
    require(caption_alignment in ("normal", "center", "left"), "unsupported caption alignment")
    require(caption_size in ("small", "footnotesize", "normalsize"), "unsupported caption size")
    return _page_configuration(
        paper, orientation, font_size, margin_mm, binding_mm=binding_mm, two_sided=two_sided)


_HEADINGS = {1: r"\section*", 2: r"\subsection*", 3: r"\subsubsection*",
             4: r"\bfseries\itshape", 5: r"\itshape", 6: r"\small\itshape"}


_BOOK_HEADINGS = {1: r"\chapter*", **{i + 1: _HEADINGS[i] for i in range(1, 6)}}


# A printed label, never a bare section number or a translated guess.
_CHAPTER_LABEL = re.compile(
    r"(?:chapter|capítulo)\s+(?:[0-9]+|(?=[MDCLXVI])M{0,3}(?:CM|CD|D?C{0,3})"
    r"(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3}))"
    r"(?:$|[ \t]*[:–—]|[ \t]+-[ \t]+|\.(?:\s|$)|[ \t]*[\r\n])",
    re.IGNORECASE,
)


def _chapter_label(block: ObservedBlock) -> bool:
    if block.reported_level not in (1, 2) or any(s.kind != "text" for s in block.spans):
        return False
    source = unicodedata.normalize("NFC", "".join(s.text for s in block.spans)).strip()
    return _CHAPTER_LABEL.match(source) is not None and not re.search(r"(?:\.{3,}|…)\s*\d+$", source)


def _numbered_titles(blocks: tuple[ObservedBlock, ...]) -> tuple[dict[int, str], dict[int, int]]:
    """Resolve detached chapter numerals without changing observations or model input."""
    def text(block: ObservedBlock) -> str:
        return " ".join("".join(s.text for s in block.spans).split())

    folios = {(b.page_number, int(text(b))) for b in blocks
              if b.role == "page_number" and re.fullmatch("[0-9]{1,9}", text(b))}
    titles: dict[int, str] = {}
    levels: dict[int, int] = {}
    for i, title in enumerate(blocks):
        if not i or title.role != "document_title" or not title.bbox or title.parent:
            continue
        marker = blocks[i-1]
        page = title.page_number
        if (marker.role != "page_number" or marker.page_number != page or not marker.bbox
                or marker.parent or marker.bbox[3] > title.bbox[1]
                or marker.bbox[2] <= title.bbox[0] or marker.bbox[0] >= title.bbox[2]):
            continue
        number = text(marker)
        if (not re.fullmatch("[0-9]{1,9}", number)
                or any((page+d, int(number)+d) in folios for d in (-1, 1))
                or not text(title) or _chapter_label(title) or re.match(r"^\d+\b", text(title))):
            continue
        sections: set[str] = set()
        running = False
        nested: dict[int, int] = {}
        path = [number]
        for j in range(i+1, len(blocks)):
            b = blocks[j]
            if b.role == "document_title":
                break
            if b.role == "header":
                running |= text(b).casefold() == f"{number}. {text(title)}".casefold()
            if b.role != "heading":
                continue
            match = re.match(r"^([0-9]+(?:\.[0-9]+){1,5})\.?\s+\S", text(b))
            if not match or not match[1].startswith(number + "."):
                path = [number]
                continue
            parts = match[1].split(".")
            if len(parts) == 2:
                sections.add(match[1])
            if path[:len(parts)-1] == parts[:-1] and b.reported_level in (2, len(parts)):
                path = parts
                nested[j] = len(parts)
            else:
                path = [number]
        if running or len(sections) >= 2:
            titles[i] = number
            levels.update(nested)
    return titles, levels


# Bibliography is literal, including symbols adjacent to letters or digits.
_REFERENCE_SYMBOL = re.compile(rf"[{GREEK_VARIABLES}{MATH_PATTERN}]")


def _reference(block: ObservedBlock) -> str:
    """Render visible spans only. Never interpolate link targets or parse prose as math."""
    parts: list[str] = []
    for span in block.spans:
        if span.kind == "math":
            parts.append(_fragment("math", span.text))
            continue
        require(span.kind in ("text", "code"), "unsupported reference span")
        validate_text(span.text, prose=False)
        # Escape source syntax first. The symbol pattern matches no ASCII TeX.
        text = _REFERENCE_SYMBOL.sub(lambda m: _fragment("math", m[0]), LatexEscaper.escape(span.text))
        if "superscript" in span.styles or "subscript" in span.styles:
            kind = "superscript" if "superscript" in span.styles else "subscript"
            text = _script_text(kind, text, span.styles)
        parts.append(text)
    return "".join(parts)


def _layout(document: PreparedDocument, body_width_bp: float) -> tuple[
        dict[str, tuple[str, str]], dict[str, str]]:
    evidence = document.evidence
    # Replay the same decisions before measurement, generation and composition.
    require(document == prepare_document(
        evidence, source_sha256=evidence.source.sha256, native_sha256=evidence.native.sha256,
        reference_sha256=document.reference_sha256, decisions=tuple(b.decision for b in document.blocks),
        problems=document.problems, scientific_problems=document.scientific_problems),
        "prepared document differs")
    assets: dict[str, str] = {}
    for asset in evidence.assets:
        blob = asset.evidence
        suffix = image_suffix(blob.data)
        require(sha256(blob.data).hexdigest() == blob.sha256 and bool(suffix)
                and (suffix == ".png") == (asset.path.startswith("code/") or
                    bool(re.fullmatch(r"rendered/[0-9a-f]{64}\.png", asset.path))),
                "asset identity or image envelope mismatch")
        assets[asset.path] = blob.sha256 + suffix
    displays = {loc: (path, width) for loc, kind, width, path in evidence.editorial or () if kind == "display"}
    margins = running_margins(evidence)
    headers: dict[str, str] = {}
    visuals: dict[str, tuple[str, str]] = {}
    group: str | None = None
    page = 0
    previous: tuple[int, ...] = (0, -1)
    for prepared, block in zip(document.blocks, evidence.blocks, strict=True):
        require(block.page_number >= page, "document page order differs")
        page = block.page_number
        match = _LOCATOR.fullmatch(block.locator)
        if match is None:
            raise ValueError("[R5-UNIT-001] unsupported locator/anchor/continuation")
        require(block.reported_anchor is None
                and (block.reported_continuation is not True or prepared.decision.action in ("continue", "translate")
                     or block.role == "reference"),
                "unsupported locator/anchor/continuation")
        prefix, _, _ = block.locator.partition("/content/")
        require(prefix.startswith(f"/pages/{page - 1}/"), "document page order differs")
        # List/index leaves retain their full native pointer without a visual parent.
        collection_leaf = block.parent is None and block.role in (
            "text", "reference", "document_title", "heading")
        require(collection_leaf or block.parent == (prefix if prefix != block.locator else None),
                "visual parent mismatch")
        if block.parent is None:
            group = block.locator if prepared.decision.action == "group" else None
        else:
            require(block.parent == group, "noncontiguous document group")
        # Native array positions, independent of geometry and reported layout indices.
        position = (page, int(match[1]), *(int(n) for n in match[2].split("/content/")[1:]))
        require(position > previous, "document block order differs")
        previous = position
        if block.role in ("heading", "document_title"):
            level = block.reported_level
            require(type(level) is int and level in _HEADINGS
                    and (block.role != "document_title" or level == 1), "unsupported heading level")
        if prepared.decision.action == "preserve":
            if block.role == "header":
                if block.locator not in margins and any(s.text.strip() for s in block.spans):
                    headers[block.locator] = _reference(block)
                continue
            if block.role == "footer":
                continue
            if block.locator in displays:
                path, width = displays[block.locator]
                visuals[block.locator] = assets[path], f"width={min(width/1000, body_width_bp):.3f}bp"
            elif block.role in ("reference", "footnote"):
                _reference(block)
            elif block.role == "page_number":
                validate_text("".join(s.text for s in block.spans), prose=True)
            else:
                if block.asset_path is None or block.asset_path not in assets:
                    raise ValueError("missing visual asset")
                options = _asset_options(block, evidence.pages[block.page_number - 1], body_width_bp)
                visuals[block.locator] = assets[block.asset_path], options
    return visuals, headers


def _prose_locators(document: PreparedDocument) -> dict[str, tuple[str, ...]]:
    return {s.locator: s.styles for b in presentation_blocks(document.evidence) for s in b.spans if s.kind == "text"}


def validate_render_inputs(document: PreparedDocument, body_width_bp: float) -> None:
    """Check only immutable inputs. Never fabricate translations or authorize a compiler."""
    _layout(document, body_width_bp)
    prose = _prose_locators(document)
    inline = {loc for loc, kind, _, _ in document.evidence.editorial or () if kind == "inline"}
    for unit in document.require_complete_units():
        for piece in unit.pieces:
            if piece.kind == "math" and piece.selection.locator in inline:
                continue
            if piece.kind != "text":
                _fragment(piece.kind, piece.raw, prose_math=piece.selection.locator in prose,
                          styles=prose.get(piece.selection.locator, ()))


def _note_order(document: PreparedDocument, rendered: dict[str, str]) -> tuple[list[int], set[int]]:
    blocks = document.evidence.blocks
    bands = note_groups(blocks)[0] if document.evidence.editorial is not None else {}
    if not bands:
        return list(range(len(blocks))), set()
    calls: dict[tuple[int, str], list[int]] = {}
    for i, b in enumerate(presentation_blocks(document.evidence)):
        if b.role != "text" or b.parent or document.blocks[i].decision.action != "translate":
            continue
        for j, s in enumerate(b.spans):
            if "superscript" in s.styles and s.text.isdecimal() and j:
                before = b.spans[j-1]
                if before.kind == "text" and (before.text.endswith((",", ".", "!", "?", ":", ";"))
                                              or s.locator.endswith("/mark")):
                    calls.setdefault((b.page_number, s.text), []).append(i)
    after: dict[int, list[int]] = {}
    members: set[int] = set()
    for start, band in bands.items():
        members.update(band)
        owner = -1
        pairs: list[tuple[int, int]] = []
        for idx in band:
            block = blocks[idx]
            if block.role == "footnote":
                label = re.match(r"^\s*(\d{1,6})[.)]\s", "".join(s.text for s in block.spans))
                if label:
                    candidates = calls.get((block.page_number, label[1]), [])
                    if (len(candidates) != 1 or not owner <= candidates[0] < start or
                            not re.match(r"^\s*" + label[1] + r"[.)]\s", rendered.get(block.locator, ""))):
                        break
                    owner = candidates[0]
            if owner < 0:
                break
            pairs.append((owner, idx))
        if len(pairs) == len(band):
            for owner, idx in pairs:
                after.setdefault(owner, []).append(idx)
        else:
            after[start] = list(band)
    order: list[int] = []
    for idx in range(len(blocks)):
        if idx not in members:
            order.append(idx)
        order.extend(after.get(idx, ()))
    require(len(order) == len(blocks) == len(set(order)), "note coverage differs")
    return order, members


def render_document(document: PreparedDocument, restored: tuple[RestoredUnit, ...],
                    objectives: tuple[str, ...], *, paper: Paper = "a4",
                    orientation: Orientation = "portrait", font_size: int = 11,
                    margin_mm: Margins = 25, navigation: Navigation = "flat",
                    binding_mm: int = 0, two_sided: bool = False,
                    page_style: PageStyle = "plain", page_numbering: PageNumbering = "arabic",
                    caption_alignment: CaptionAlignment = "normal", caption_size: CaptionSize = "small",
                    document_class: DocumentClass = "article") -> str:
    """Compose an admitted, complete document; caller pins confirmed objectives.

    Reuse preparation invariants, without changing decisions or source findings.
    Stage the exact evidence images separately under assets/<sha256>.<suffix>.
    """
    class_options, geometry_options, body_width_bp = resolve_presentation(
        paper, orientation, font_size, margin_mm, navigation, binding_mm, two_sided,
        page_style, page_numbering, caption_alignment, caption_size, document_class)
    evidence = document.evidence
    assets, headers = _layout(document, body_width_bp)
    units = document.require_complete_units()
    require(len(units) == len(restored) == len(objectives)
            and len(set(objectives)) == len(objectives), "document objective coverage mismatch")
    prose = _prose_locators(document)
    inline = {loc: (width, path.removeprefix("rendered/"))
              for loc, kind, width, path in evidence.editorial or () if kind == "inline"}
    terminals = {loc: value for loc, kind, _, value in evidence.editorial or () if kind == "terminal"}
    rendered = {u.block_locator: _unit(u, r, o, prose, inline, terminals)
                for u, r, o in zip(units, restored, objectives, strict=True)}
    restorations = {u.block_locator: r for u, r in zip(units, restored, strict=True)}
    headings = _HEADINGS
    if document_class == "book":
        headings = _BOOK_HEADINGS
        class_options += ",openany" if two_sided else ",oneside,openany"
    preamble = _PREAMBLE.replace("11pt,a4paper", class_options).replace(
        "a4paper,margin=25mm", geometry_options)
    if document_class == "book":
        preamble = preamble.replace("]{article}", "]{book}", 1)
    preamble = preamble.replace(r"\pagestyle{plain}", r"\pagestyle{" + _PAGE_STYLES[page_style] + "}")
    if navigation == "hierarchical" and any((b.reported_level or 0) > 3 for b in evidence.blocks):
        # hyperref otherwise omits deep bookmarks even when explicitly emitted.
        preamble = preamble.replace("unicode,hidelinks", "unicode,hidelinks,bookmarksdepth=5")
    if page_numbering != "arabic":
        preamble = preamble.replace(r"\begin{document}", r"\begin{document}" + "\n"
                                    + r"\pagenumbering{" + page_numbering + "}")
    lines = [preamble]
    group: str | None = None
    footer_page: int | None = None
    bookmark_path: list[int] = []
    titles, levels = _numbered_titles(evidence.blocks)
    order, in_notes = _note_order(document, rendered)
    between = {loc: (cut, target) for loc, kind, cut, target in evidence.editorial or () if kind == "between"}
    prose = {loc for loc, kind, _, _ in evidence.editorial or () if kind == "run_in"}
    lower: dict[str, str] = {}
    for i in order:
        prepared, block = document.blocks[i], evidence.blocks[i]
        if (block.parent is None or block.locator in prose) and group is not None:
            lines.append(r"\end{sourcegroup}")
            group = None
        if i + 1 in titles:
            lines.append("% source " + block.locator)
            continue
        # Anchor each consecutive run to its source position, never to an output page number.
        if (prepared.decision.action == "preserve" and block.role in ("header", "footer")
                and block.locator not in headers):
            lines.append("% running margin " + block.locator)
            continue
        note = block.role == "footnote" and block.parent is None and evidence.editorial is not None
        footer = block.role in ("footer", "page_number") or i in in_notes or note
        if footer_page is not None and (not footer or footer_page != block.page_number):
            lines.append(r"\end{sourcefooter}")
            footer_page = None
        if footer:
            lines.append(r"\begin{sourcefooter}" if footer_page is None else r"\nobreak")
            footer_page = block.page_number
        action = prepared.decision.action
        if action == "continue":
            # All member provenance is emitted at the paragraph leader.
            continue
        lines.append("% source " + block.locator)
        if isinstance(prepared.unit, ContinuedUnit):
            lines.extend("% source " + member for member in prepared.unit.members[1:])
        if action == "group":
            group = block.locator
            lines.append(r"\begin{sourcegroup}{" + block.locator + "}")
        elif block.role in _AUXILIARY_LABELS:
            body = headers[block.locator] if block.role == "header" else rendered[block.locator]
            lines.append(r"\begin{sourceauxiliary}")
            lines.append(r"{\footnotesize\textit{" + _AUXILIARY_LABELS[block.role] + "}" + body + r"\par}")
            lines.append(r"\end{sourceauxiliary}")
        elif action == "translate":
            body = rendered[block.locator]
            if block.locator in between:
                cut, target = between[block.locator]
                require(0 < cut < 1000000 and block.role == "text" and not group
                        and i+1 < len(evidence.blocks) and evidence.blocks[i+1].locator == target
                        and evidence.blocks[i+1].role == "equation" and target in assets,
                        "invalid interleaved display")
                filename, options = assets[target]
                image = "{assets/" + filename + "}"
                lines.append(r"\begingroup\setbox0=\hbox{\includegraphics" + image + "}")
                lines.append(r"\tradTrim=" + f"{1-cut/1000000:.6f}" + r"\ht0\relax")
                lines.append(r"\noindent\makebox[\linewidth][c]{\includegraphics[trim=0 {\the\tradTrim} 0 0,clip,"
                             + options + "]" + image + r"}\par\endgroup")
                lower[target] = f"{cut/1000000:.6f}"
            if block.role in ("heading", "document_title"):
                level = block.reported_level
                assert level is not None
                if i in titles:
                    body = titles[i] + " " + body
                if document_class == "book":
                    level = levels.get(i, level)
                chapter = document_class == "book" and (i in titles or _chapter_label(block))
                is_title = block.role == "document_title" and not chapter
                if is_title:
                    lines.append(r"\begin{center}")
                spans = restorations[block.locator].spans
                # A bookmark is navigation, not a new heading or an inferred hierarchy.
                if all(span.kind == "text" for span in spans) and all(
                    c.isalnum() or c in " .,:;!?¿¡()-–—" for span in spans for c in span.text
                ):
                    destination = "r5.heading" + block.locator.replace("/", ".")
                    depth = 0
                    if navigation == "hierarchical":
                        if block.role == "document_title":
                            bookmark_path.clear()
                        else:
                            while bookmark_path and bookmark_path[-1] >= level:
                                bookmark_path.pop()
                            if bookmark_path and bookmark_path[-1] != level - 1:
                                bookmark_path.clear()
                            depth = len(bookmark_path)
                            bookmark_path.append(level)
                    bookmark = rf"\pdfbookmark[{depth}]{{" + body + "}{" + destination + "}"
                else:
                    bookmark = None
                    bookmark_path.clear()
                if is_title:
                    anchor = r"\leavevmode" + bookmark if bookmark is not None else ""
                    if bookmark is None:
                        lines.append("% navigation: heading PDF string not supported")
                    lines.append(r"{\LARGE\bfseries " + anchor + body + r"\par}")
                    lines.append(r"\end{center}")
                else:
                    anchor = r"\leavevmode" + bookmark if bookmark is not None else ""
                    command = headings[1 if chapter else level]
                    if level <= (4 if document_class == "book" else 3):
                        lines.append(command + "{" + anchor + body + "}")
                        if command == r"\chapter*":
                            lines.append(r"\thispagestyle{" + _PAGE_STYLES[page_style] + "}")
                    else:
                        # Avoid article's run-in headings swallowing the next block.
                        lines.append("{" + command + " " + anchor + body + r"\par}\nobreak")
                    if bookmark is None:
                        lines.append("% navigation: heading PDF string not supported")
            else:
                if block.role == "caption" and block.locator not in prose:
                    alignment = _CAPTION_ALIGNMENTS[caption_alignment]
                    lines.append("{\\" + caption_size + alignment + r"\itshape " + body + r"\par}")
                elif block.role == "footer":
                    lines.append(r"{\footnotesize\textit{Pie de origen: }" + body + r"\par}")
                elif note:
                    lines.append(r"{\footnotesize " + body + r"\par}")
                elif block.role == "footnote":
                    if group is None:
                        lines.append(r"\begin{sourceauxiliary}\footnotesize\textit{Nota de origen: }")
                    lines.append(r"{\footnotesize " + body + r"\par}")
                    if group is None:
                        lines.append(r"\end{sourceauxiliary}")
                else:
                    lines.append(body + r"\par")
        elif action == "preserve":
            if block.role == "footnote" and block.locator not in assets:
                lines.append(r"{\footnotesize " + _reference(block) + r"\par}")
            elif block.role == "reference":
                lines.append(r"{\raggedright\noindent " + _reference(block) + r"\par}")
            elif block.role == "page_number":
                literal = "".join(s.text for s in block.spans)
                lines.append(r"{\small Folio de origen: " + LatexEscaper.escape(literal) + r"\par}")
            else:
                if block.bbox is None:
                    lines.append("% visual scale: source bbox absent; development bound")
                filename, options = assets[block.locator]
                if block.locator in lower:
                    lines.append(r"\begingroup\setbox0=\hbox{\includegraphics{assets/" + filename + "}}")
                    lines.append(r"\tradTrim=" + lower[block.locator] + r"\ht0\relax")
                    options = r"trim=0 0 0 {\the\tradTrim},clip," + options
                lines.append(r"\noindent\makebox[\linewidth][c]{\includegraphics[" + options + "]{assets/"
                             + filename + r"}}\par")
                if block.locator in lower:
                    lines.append(r"\endgroup")
        else:
            raise ValueError("unresolved composition block")
    if group is not None:
        lines.append(r"\end{sourcegroup}")
    if footer_page is not None:
        lines.append(r"\end{sourcefooter}")
    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"
