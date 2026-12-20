"""The addresses a module or a stylesheet names, read as the browser reads its language.

The cache key and the render's snapshot hold every file a scene reaches (render.sources), so the
addresses must be found as JavaScript and CSS find them. Read with a pattern over the text, an
import with a comment before its string, `from /* palette */ './helper.js'`, was missed, and an
import in a comment was followed to a file that did not exist (GPT's review R23-F1); `URL(...)`
in capitals, which CSS takes as url(), was missed (R23-F2); and an escaped pair of surrogates,
`\\uD83D\\uDE00`, was kept as two lone code points, which no address can hold (R23-F3).

js_specs walks a module's tokens, skipping comments and reading strings, template literals and
regular expressions whole, and takes the string of each static import or re-export and of each
dynamic import whose address is written as a literal. css_specs walks a stylesheet's tokens,
skipping comments, and takes each url() in any case, quoted or bare, each @import's string, and
each string in an image-set(). An address computed at run time is not found (EVALUATION.md,
Honest limits).
"""
from __future__ import annotations
import re

_WS = " \t\n\r\f\v\u00a0\ufeff\u2028\u2029"
_REGEX_AFTER = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do",
                "else", "yield", "await"}


def _pairs(s: str) -> str:
    """A string's UTF-16 surrogate pairs joined into the character they spell, as JavaScript reads
    them; a lone surrogate, which no address can hold, is U+FFFD, as the browser writes it."""
    s = re.sub("[\ud800-\udbff][\udc00-\udfff]",
               lambda m: chr(0x10000 + ((ord(m.group()[0]) - 0xD800) << 10) + (ord(m.group()[1]) - 0xDC00)), s)
    return re.sub("[\ud800-\udfff]", "\ufffd", s)


def js_unescape(s: str) -> str:
    """A JavaScript string literal's text: its escapes read as JavaScript reads them."""
    def one(m):
        e = m.group(1)
        if e[0] == "u":
            return chr(int(e[2:-1] if e[1] == "{" else e[1:], 16))
        if e[0] == "x":
            return chr(int(e[1:], 16))
        if e[0] == "\r":
            return ""
        return {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0", "\n": "",
                "\u2028": "", "\u2029": ""}.get(e, e)
    return _pairs(re.sub(r"\\(u\{[0-9A-Fa-f]+\}|u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2}|\r\n?|[\s\S])", one, s))


def css_unescape(s: str) -> str:
    """A CSS string's or url()'s text: a backslash and up to six hex digits (and one space after
    them) is that character; a backslash and a newline is nothing; a backslash and any other
    character is that character."""
    def one(m):
        e = m.group(1)
        if e in ("\n", "\r\n", "\r", "\f"):
            return ""
        if re.fullmatch(r"[0-9A-Fa-f]{1,6}\s?", e):
            v = int(e.strip(), 16)
            return chr(v) if 0 < v <= 0x10FFFF and not 0xD800 <= v <= 0xDFFF else "\ufffd"
        return e
    return re.sub(r"\\([0-9A-Fa-f]{1,6}(?:\r\n|\s)?|\r\n|[\s\S])", one, s)


# --- JavaScript --------------------------------------------------------------------------------

def _js_string(src: str, i: int) -> tuple[str, int]:
    q, j = src[i], i + 1
    while j < len(src):
        c = src[j]
        if c == "\\":
            j += 2
            continue
        if c == q or c in "\n\r":
            break
        j += 1
    return src[i + 1:j], j + 1


def _js_tokens(src: str, i: int = 0, in_template: bool = False) -> tuple[list[tuple[str, str | None]], int]:
    """Tokens from i: (kind, text), kind one of id, str (a quoted string's raw text), tpl (a
    template literal with no substitution, its raw text), tplx (one with substitutions, whose
    tokens follow it), num, re, p (one punctuation character). Comments are skipped. With
    in_template, stops after the "}" that closes a substitution."""
    toks: list[tuple[str, str | None]] = []
    depth = 0
    n = len(src)

    def last():
        return toks[-1] if toks else None

    while i < n:
        c = src[i]
        if c in _WS:
            i += 1
        elif src.startswith("//", i):
            while i < n and src[i] not in "\n\r\u2028\u2029":
                i += 1
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif c in "'\"":
            text, i = _js_string(src, i)
            toks.append(("str", text))
        elif c == "`":
            i, inner, raw = _js_template(src, i + 1)
            if inner is None:
                toks.append(("tpl", raw))
            else:
                toks.append(("tplx", None))
                toks.extend(inner)
        elif c == "/":
            p = last()
            if p is None or (p[0] == "p" and p[1] not in ")]") or (p[0] == "id" and p[1] in _REGEX_AFTER):
                j, cls = i + 1, False
                while j < n and src[j] not in "\n\r":
                    if src[j] == "\\":
                        j += 2
                        continue
                    if src[j] == "[":
                        cls = True
                    elif src[j] == "]":
                        cls = False
                    elif src[j] == "/" and not cls:
                        break
                    j += 1
                j += 1
                while j < n and (src[j].isalnum() or src[j] in "_$"):
                    j += 1
                toks.append(("re", None))
                i = j
            else:
                toks.append(("p", "/"))
                i += 1
        elif c.isalpha() or c in "_$\\" or ord(c) > 127:
            j = i
            while j < n and (src[j].isalnum() or src[j] in "_$\\\u200c\u200d" or ord(src[j]) > 127):
                j += 2 if src[j] == "\\" else 1
            toks.append(("id", src[i:j]))
            i = j
        elif c.isdigit() or (c == "." and i + 1 < n and src[i + 1].isdigit()):
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in "._"):
                j += 1
            toks.append(("num", src[i:j]))
            i = j
        else:
            if in_template:
                if c == "{":
                    depth += 1
                elif c == "}":
                    if depth == 0:
                        return toks, i + 1
                    depth -= 1
            toks.append(("p", c))
            i += 1
    return toks, i


def _js_template(src: str, i: int) -> tuple[int, list | None, str]:
    """From just after a backquote: the index after its closing backquote, the tokens of its
    substitutions (None where it has none) and its raw text."""
    inner: list | None = None
    start = i
    while i < len(src):
        c = src[i]
        if c == "\\":
            i += 2
        elif c == "`":
            return i + 1, inner, src[start:i]
        elif src.startswith("${", i):
            toks, i = _js_tokens(src, i + 2, in_template=True)
            inner = (inner or []) + toks
        else:
            i += 1
    return i, inner, src[start:i]


def js_specs(src: str, dynamic: bool = True) -> list[str]:
    """The address of each static import, re-export and (with dynamic) literal dynamic import in
    a module, in order."""
    toks, _ = _js_tokens(src)
    out = []
    lit = ("str", "tpl")

    def from_after(k: int) -> int | None:
        """The index of the string after "from", scanning from k at brace depth 0."""
        depth = 0
        for m in range(k, min(len(toks), k + 4000)):
            kind, text = toks[m]
            if kind == "p" and text in "{":
                depth += 1
            elif kind == "p" and text == "}":
                depth -= 1
            elif depth == 0 and kind == "p" and text == ";":
                return None
            elif depth == 0 and kind in lit:
                return None
            elif depth == 0 and (kind, text) == ("id", "from"):
                return m + 1 if m + 1 < len(toks) and toks[m + 1][0] in lit else None
        return None

    for k, (kind, text) in enumerate(toks):
        if kind != "id" or k + 1 >= len(toks) or (k > 0 and toks[k - 1] == ("p", ".")):
            continue
        nxt = toks[k + 1]
        at = None
        if text == "import":
            if nxt[0] in lit:
                at = k + 1
            elif nxt == ("p", "(") and dynamic:
                at = k + 2 if k + 2 < len(toks) and toks[k + 2][0] in lit and \
                    (k + 3 >= len(toks) or toks[k + 3] in (("p", ")"), ("p", ","))) else None
            elif nxt[0] == "id" or nxt in (("p", "{"), ("p", "*")):
                at = from_after(k + 1)
        elif text == "export" and nxt in (("p", "{"), ("p", "*")):
            at = from_after(k + 1)
        if at is not None:
            out.append(js_unescape(toks[at][1]))
    return out


# --- CSS ---------------------------------------------------------------------------------------

def _css_string(src: str, i: int) -> tuple[str, int]:
    q, j = src[i], i + 1
    while j < len(src):
        c = src[j]
        if c == "\\":
            j += 2
            continue
        if c == q or c in "\n\r\f":
            break
        j += 1
    return css_unescape(src[i + 1:j]), j + 1


def _css_ident(src: str, i: int) -> tuple[str, int]:
    j = i
    while j < len(src) and (src[j].isalnum() or src[j] in "-_\\" or ord(src[j]) > 127):
        if src[j] == "\\":
            m = re.match(r"\\(?:[0-9A-Fa-f]{1,6}\s?|[\s\S])", src[j:])
            j += len(m.group()) if m else 1
        else:
            j += 1
    return css_unescape(src[i:j]), j


def css_specs(src: str) -> list[str]:
    """Each url() in any case, quoted or bare, each @import's string and each string in an
    image-set() in a stylesheet, as CSS reads them."""
    out: list[str] = []
    calls: list[str] = []          # the functions whose parentheses we are in
    want_import = False
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif c in "'\"":
            s, i = _css_string(src, i)
            if want_import or (calls and calls[-1] in ("image-set", "-webkit-image-set")):
                out.append(s)
            want_import = False
        elif c == "@":
            name, i = _css_ident(src, i + 1)
            want_import = name.lower() == "import"
        elif c.isalpha() or c in "_\\" or ord(c) > 127 or (c == "-" and i + 1 < n and not src[i + 1].isdigit()):
            name, i = _css_ident(src, i)
            name = name.lower()
            if i < n and src[i] == "(":
                i += 1
                if name == "url":
                    while i < n and src[i] in _WS:
                        i += 1
                    if i < n and src[i] in "'\"":
                        s, i = _css_string(src, i)
                        j = src.find(")", i)
                        i = n if j < 0 else j + 1
                    else:
                        m = re.match(r"((?:[^'\"()\s\\]|\\(?:[0-9A-Fa-f]{1,6}\s?|[^\n]))*)\s*\)?", src[i:])
                        s, i = css_unescape(m.group(1)), i + len(m.group())
                    out.append(s)
                    want_import = False
                else:
                    calls.append(name)
        elif c == "(":
            calls.append("")
            i += 1
        elif c == ")":
            if calls:
                calls.pop()
            i += 1
        else:
            if c in ";{}":
                want_import = False
            i += 1
    return out
