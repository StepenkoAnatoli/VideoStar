"""The addresses a module or a stylesheet names, read as the browser reads its language.

The cache key and the render's snapshot hold every file a scene reaches (render.sources), so the
addresses must be found as JavaScript and CSS find them. Read with a pattern over the text, an
import with a comment before its string, `from /* palette */ './helper.js'`, was missed, and an
import in a comment was followed to a file that did not exist (GPT's review R23-F1); `URL(...)`
in capitals, which CSS takes as url(), was missed (R23-F2); and an escaped pair of surrogates,
`\\uD83D\\uDE00`, was kept as two lone code points, which no address can hold (R23-F3).

A module's static imports and re-exports are read by V8 itself, through Node
(module_imports.mjs): a hand-written reader of JavaScript's grammar took `x++ / 2` for a regular
expression and missed the import after it, missed `import from from './helper.js'`, and stopped
reading an import clause after 4,000 tokens (GPT's review R24-F1 and R24-F2). A dynamic import,
`import('./x.js')`, is not one V8 lists before the module runs, so it is read by acorn, the parser
Node ships (module_imports.mjs; GPT's review R26-F1), or, where acorn cannot read a module, found
by walking the module's tokens (js_dynamic), which cannot fail. A file found that way, and every
file a stylesheet names, is loaded only if the page asks for it, so one that is missing is left
out, not refused (render.sources). css_specs walks a stylesheet's tokens as CSS
Syntax Level 3 does: comments, CSS's own whitespace and escapes, each url() in any case, quoted
or bare, each @import's string, and each string in an image-set(). An address computed at run
time is not found (EVALUATION.md, Honest limits).
"""
from __future__ import annotations
import json, os, re, subprocess, unicodedata

_LINE = "\n\r\u2028\u2029"


def _js_space(c: str) -> bool:
    """JavaScript's white space and line terminators: tab, vertical tab, form feed, the BOM, every
    space separator (U+2003 among them) and the four line ends."""
    return c in "\t\v\f\ufeff" or c in _LINE or unicodedata.category(c) == "Zs"

_REGEX_AFTER = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do",
                "else", "yield", "await"}


def _pairs(s: str) -> str:
    """A string's UTF-16 surrogate pairs joined into the character they spell, as JavaScript reads
    them; a lone surrogate, which no address can hold, is U+FFFD, as the browser writes it."""
    s = re.sub("[\ud800-\udbff][\udc00-\udfff]",
               lambda m: chr(0x10000 + ((ord(m.group()[0]) - 0xD800) << 10) + (ord(m.group()[1]) - 0xDC00)), s)
    return re.sub("[\ud800-\udfff]", "\ufffd", s)


def js_unescape(s: str) -> str:
    """A JavaScript string literal's text: its escapes read as JavaScript reads them. An escape
    past U+10FFFF, which JavaScript refuses, raises ValueError."""
    def one(m):
        e = m.group(1)
        if e[0] == "u":
            v = int(e[2:-1] if e[1] == "{" else e[1:], 16)
            if v > 0x10FFFF:
                raise ValueError(f"\\{e} is past U+10FFFF, which no JavaScript string holds")
            return chr(v)
        if e[0] == "x":
            return chr(int(e[1:], 16))
        if e[0] == "\r":
            return ""
        return {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0", "\n": "",
                "\u2028": "", "\u2029": ""}.get(e, e)
    return _pairs(re.sub(r"\\(u\{[0-9A-Fa-f]+\}|u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2}|\r\n?|[\s\S])", one, s))


def css_unescape(s: str) -> str:
    """A CSS string's or url()'s text: a backslash and up to six hex digits, and one white space
    after them, is that character; a backslash and a line end is nothing; a backslash and any other
    character is that character. White space is CSS's own (space, tab, line feed, carriage return,
    form feed, and CRLF as one): a no-break space after a hex escape is part of the name, where
    Python's \\s took it away (GPT's review R24-F4)."""
    def one(m):
        e = m.group(1)
        if e in ("\n", "\r\n", "\r", "\f"):
            return ""
        h = re.match(r"[0-9A-Fa-f]{1,6}", e)
        if h:
            v = int(h.group(), 16)
            return chr(v) if 0 < v <= 0x10FFFF and not 0xD800 <= v <= 0xDFFF else "\ufffd"
        return e
    return re.sub(r"\\([0-9A-Fa-f]{1,6}(?:\r\n|[ \t\n\r\f])?|\r\n|[\s\S])", one, s)


# --- JavaScript --------------------------------------------------------------------------------

def _js_string(src: str, i: int) -> tuple[str, int]:
    q, j = src[i], i + 1
    while j < len(src):
        c = src[j]
        if c == "\\":
            # a backslash and a line end is a line continuation; CRLF is one line end, so both
            # characters go with it: taken one at a time, the LF ended the string (GPT's review R24-F3)
            j += 3 if src.startswith("\r\n", j + 1) else 2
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

    if i == 0 and src.startswith("#!"):           # a hashbang line is a comment (GPT's review R24-F2)
        while i < n and src[i] not in _LINE:
            i += 1
    while i < n:
        c = src[i]
        if _js_space(c):
            i += 1
        elif src.startswith("//", i):
            while i < n and src[i] not in _LINE:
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
            operand = ("id", "num", "str", "tpl", "re")
            # x++ / 2 and x-- / 2 divide: the ++ ends an operand (GPT's review R24-F1); so does a
            # keyword used as a property name, o.of / 2
            postfix = len(toks) >= 3 and toks[-1] == toks[-2] and toks[-1] in (("p", "+"), ("p", "-")) and \
                (toks[-3][0] in operand or toks[-3] in (("p", ")"), ("p", "]")))
            keyword = p is not None and p[0] == "id" and p[1] in _REGEX_AFTER and not (len(toks) >= 2 and toks[-2] == ("p", "."))
            if not postfix and (p is None or (p[0] == "p" and p[1] not in ")]") or keyword):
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
        elif c.isalpha() or c in "_$\\" or (ord(c) > 127 and not _js_space(c)):
            j = i
            # a no-break space or any other white space ends a name, though it is past ASCII: read as
            # part of it, import\u00a0('./x.js') was a name, not an import (GPT's review R25-F1)
            while j < n and (src[j].isalnum() or src[j] in "_$\\\u200c\u200d" or (ord(src[j]) > 127 and not _js_space(src[j]))):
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


HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "module_imports.mjs")


def static_imports(sources: list[str]) -> list[list[str]]:
    """Each module's static imports and re-exports, as V8 parses it (module_imports.mjs). A module
    V8 cannot parse, the browser cannot load either, so it is refused with V8's own message."""
    return [s for s, _ in module_imports(sources)]


def module_imports(sources: list[str]) -> list[tuple[list[str], list[str]]]:
    """Each module's static imports (V8's reading) and its literal dynamic imports (acorn's, or
    js_dynamic's where acorn cannot read it). A module V8 cannot parse raises ValueError."""
    todo = [t for t in dict.fromkeys(sources) if t not in _READ]
    if todo:
        for t, got in zip(todo, _v8(todo)):
            _READ[t] = got
    out = []
    for t in sources:
        got = _READ[t]
        if isinstance(got, str):
            raise ValueError(f"a module the browser cannot load: {got}")
        static, dyn = got
        out.append((static, [d for d in (js_dynamic(t) if dyn is None else dyn) if d not in static]))
    return out


# a module's text -> its static imports and acorn's dynamic ones (None where acorn could not read
# it), or V8's error, read once a run
_READ: dict[str, tuple[list[str], list[str] | None] | str] = {}


def _v8(sources: list[str]) -> list[list[str] | str]:
    try:
        r = subprocess.run(["node", "--no-warnings", "--experimental-vm-modules", "--expose-internals", HELPER],
                           input=json.dumps(sources),
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
    except FileNotFoundError:
        raise RuntimeError("finding a scene's imports needs Node.js, which reads them as V8 does") from None
    if r.returncode != 0:
        raise RuntimeError(f"module_imports.mjs failed: {r.stderr.strip()[-500:]}")
    return [got["error"] if "error" in got else
            ([_pairs(x) for x in got["imports"]], None if got.get("dynamic") is None else [_pairs(x) for x in got["dynamic"]])
            for got in json.loads(r.stdout)]


def js_dynamic(src: str) -> list[str]:
    """The address of each dynamic import whose whole argument is a string or a template literal
    with no substitution, found by walking the module's tokens: used only where acorn cannot read
    the module. The walk can misread the grammar (a regular expression after ")" read as tokens),
    so it never fails: a literal it cannot read gives no address, and a module it cannot walk
    gives none (GPT's review R26-F1)."""
    try:
        toks, _ = _js_tokens(src)
    except (RecursionError, ValueError, IndexError):
        return []
    out = []
    for k, (kind, text) in enumerate(toks):
        if (kind, text) != ("id", "import") or k + 3 > len(toks) or (k > 0 and toks[k - 1] == ("p", ".")):
            continue
        if toks[k + 1] != ("p", "("):
            continue
        # the argument may sit in parentheses of its own, import(('./x.js')) (GPT's review R25-F1)
        m, depth = k + 2, 0
        while m < len(toks) and toks[m] == ("p", "("):
            m, depth = m + 1, depth + 1
        if m >= len(toks) or toks[m][0] not in ("str", "tpl"):
            continue
        e = m + 1
        while depth and e < len(toks) and toks[e] == ("p", ")"):
            e, depth = e + 1, depth - 1
        if depth == 0 and (e == len(toks) or toks[e] in (("p", ")"), ("p", ","))):
            try:
                out.append(js_unescape(toks[m][1]))
            except ValueError:
                pass
    return out


def js_specs(src: str, dynamic: bool = True) -> list[str]:
    """The address of each static import and re-export in a module (V8's reading), then, with
    dynamic, of each literal dynamic import (acorn's reading, or js_dynamic's)."""
    found, dyn = module_imports([src])[0]
    return found + (dyn if dynamic else [])


def js_decode(data: bytes) -> str:
    """A module's text as the browser decodes a module script: always UTF-8, a byte-order mark
    taken away, and each byte that is not UTF-8 read as U+FFFD, not refused: a module with byte
    0xFF in a comment renders (GPT's review R26-F2)."""
    return data.decode("utf-8-sig", errors="replace")


# --- CSS --------------------------------------------------------------------------------------

# the labels the Encoding Standard reads as windows-1252, which Python's latin-1 is not
_WIN1252 = {"ansi_x3.4-1968", "ascii", "cp1252", "cp819", "csisolatin1", "ibm819", "iso-8859-1", "iso-ir-100",
            "iso8859-1", "iso88591", "iso_8859-1", "iso_8859-1:1987", "l1", "latin1", "us-ascii", "windows-1252",
            "x-cp1252"}
_CSS_CODECS = {"utf-8": "utf-8", "unicode-1-1-utf-8": "utf-8", "utf8": "utf-8", "utf-16": "utf-8", "utf-16le": "utf-8",
               "utf-16be": "utf-8", **{l: "cp1252" for l in _WIN1252},
               **{f"iso-8859-{k}": f"iso8859-{k}" for k in (2, 3, 4, 5, 6, 7, 8, 10, 13, 14, 15, 16)},
               **{f"windows-{k}": f"cp{k}" for k in range(1250, 1259) if k != 1252},
               "koi8-r": "koi8-r", "koi8-u": "koi8-u", "shift_jis": "shift_jis", "sjis": "shift_jis",
               "euc-jp": "euc-jp", "gbk": "gbk", "gb2312": "gbk", "gb18030": "gb18030", "big5": "big5",
               "euc-kr": "euc-kr"}


def css_decode(data: bytes) -> str:
    """A stylesheet's text as CSS Syntax Level 3 decodes it: a byte-order mark (UTF-8 or UTF-16)
    first, then an @charset rule at its very start, whose UTF-16 labels read as UTF-8, then the
    page's own UTF-8; each byte the encoding cannot read is U+FFFD, not refused (GPT's review
    R26-F2). Labels outside this table are read as UTF-8 (EVALUATION.md, Honest limits)."""
    for bom, enc in ((b"\xef\xbb\xbf", "utf-8"), (b"\xfe\xff", "utf-16-be"), (b"\xff\xfe", "utf-16-le")):
        if data.startswith(bom):
            return data[len(bom):].decode(enc, errors="replace")
    m = re.match(rb'@charset "([\x00-\x21\x23-\x7f]*)";', data[:1024])
    enc = _CSS_CODECS.get(m.group(1).decode("ascii").strip().lower(), "utf-8") if m else "utf-8"
    return data.decode(enc, errors="replace")

_CSS_WS = " \t\n\r\f"
_CSS_ESC = re.compile(r"\\(?:[0-9A-Fa-f]{1,6}(?:\r\n|[ \t\n\r\f])?|\r\n|[^\n\r\f])")


def _css_string(src: str, i: int) -> tuple[str | None, int]:
    """A string token from its quote: its text and the index after it. A line end inside it makes
    a bad string, which the browser drops with its declaration: its text is None, and it ends
    before the line end, as CSS reads it."""
    q, j = src[i], i + 1
    while j < len(src):
        c = src[j]
        if c == "\\":
            # an escaped line end continues the string (GPT's review R24-F3)
            j += 2
            continue
        if c == q:
            return css_unescape(src[i + 1:j]), j + 1
        if c == "\n":
            return None, j
        j += 1
    return css_unescape(src[i + 1:j]), j               # the end of the sheet closes it


def _css_skip(src: str, i: int) -> int:
    """The index after the white space and comments from i."""
    while i < len(src):
        if src[i] in _CSS_WS:
            i += 1
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = len(src) if j < 0 else j + 2
        else:
            break
    return i


def _bad_url_end(src: str, i: int) -> int:
    """The index after a bad url's remnants, as CSS consumes them: to its ")" or the end, a valid
    escape (a backslash not before a line end) read whole, so an escaped ")" does not end it
    (GPT's review R26-F3)."""
    n = len(src)
    while i < n:
        if src[i] == ")":
            return i + 1
        if src[i] == "\\" and i + 1 < n and src[i + 1] != "\n":
            m = _CSS_ESC.match(src, i)
            i = m.end() if m else i + 2
        else:
            i += 1
    return n


# code points a bare url may not hold: the browser makes the url bad (GPT's review R26-F3)
_NONPRINTABLE = set(map(chr, [*range(0x00, 0x09), 0x0B, *range(0x0E, 0x20), 0x7F]))


def css_preprocess(src: str) -> str:
    """A stylesheet's text as CSS reads it before its tokens: CRLF, CR and form feed are one line
    feed, and U+0000 and any surrogate are U+FFFD, so url(foo<NUL>.png) names foo\ufffd.png, as
    the browser fetches it (GPT's review R26-F4)."""
    src = src.replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n")
    return re.sub("[\x00\ud800-\udfff]", "\ufffd", src)


def _css_ident(src: str, i: int) -> tuple[str, int]:
    j = i
    while j < len(src):
        c = src[j]
        if c == "\\":
            m = _CSS_ESC.match(src, j)
            if not m or src[j + 1:j + 2] in ("\n", "\r", "\f"):
                break
            j = m.end()
        elif c.isalnum() or c in "-_" or ord(c) > 127:
            j += 1
        else:
            break
    return css_unescape(src[i:j]), j


def _css_ident_start(src: str, i: int) -> bool:
    c = src[i]
    if c.isalpha() or c == "_" or ord(c) > 127:
        return True
    if c == "\\":
        return src[i + 1:i + 2] not in ("", "\n", "\r", "\f")
    if c == "-":
        d = src[i + 1:i + 2]
        return d == "-" or (d != "" and (d.isalpha() or d == "_" or ord(d) > 127)) or \
            (d == "\\" and src[i + 2:i + 3] not in ("", "\n", "\r", "\f"))
    return False


def css_specs(src: str) -> list[str]:
    """Each url() in any case, quoted or bare, each @import's string and each string in an
    image-set() in a stylesheet, as CSS Syntax Level 3 tokenizes it. A url( and a string is an
    address only where a ")" follows it, with white space and comments between: url("a.png" junk)
    is dropped by the browser (GPT's review R26-F3)."""
    src = css_preprocess(src)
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
            if s is not None and (want_import or (calls and calls[-1] in ("image-set", "-webkit-image-set"))):
                out.append(s)
            want_import = False
        elif c == "@" and i + 1 < n and _css_ident_start(src, i + 1):
            name, i = _css_ident(src, i + 1)
            want_import = name.lower() == "import"
        elif _css_ident_start(src, i):
            name, i = _css_ident(src, i)
            name = name.lower()
            if i < n and src[i] == "(":
                i += 1
                if name == "url":
                    j = i
                    while j < n and src[j] in _CSS_WS:
                        j += 1
                    if j < n and src[j] in "'\"":
                        # url( and a string is a function: what follows is tokens as anywhere,
                        # so a comment may hold a ")" (GPT's review R24-F4)
                        s, i = _css_string(src, j)
                        k = _css_skip(src, i)
                        if s is not None and k < n and src[k] == ")":
                            out.append(s)
                            i = k + 1
                        else:
                            calls.append("url")
                    else:
                        # a bare url: everything to its ")", escapes read, white space at its end
                        k, buf = j, []
                        while k < n and src[k] != ")":
                            if src[k] == "\\":
                                m = _CSS_ESC.match(src, k)
                                if not m or src[k + 1:k + 2] in ("\n", ""):
                                    # a backslash and a line end is no valid escape in a bare url:
                                    # the whole url is bad, no address; read as an escape, a
                                    # name was cut at it (GPT's review R25-F3)
                                    buf = None
                                    break
                                buf.append(m.group())
                                k = m.end()
                            elif src[k] in _CSS_WS:
                                k2 = k
                                while k2 < n and src[k2] in _CSS_WS:
                                    k2 += 1
                                if k2 >= n or src[k2] == ")":
                                    k = k2
                                    break
                                buf = None                 # white space inside: a bad url
                                break
                            elif src[k] in "'\"(" or src[k] in _NONPRINTABLE:
                                buf = None
                                break
                            else:
                                buf.append(src[k])
                                k += 1
                        if buf is not None:
                            out.append(css_unescape("".join(buf)))
                            i = k + 1 if k < n else n
                        else:                              # a bad url, to its ")"
                            i = _bad_url_end(src, k)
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
