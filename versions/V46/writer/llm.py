"""One small interface for any language model, and a meter that stops the spending.

A Request is a system text and turns of text and pictures. `want` says what must come back: plain
"text", "json" (one JSON object) or "tool" (the arguments of one named tool, with a JSON Schema).
A Reply holds the text, the tool arguments if a tool was called, and the tokens used.

Two adapters speak HTTP with the standard library only:
  OpenAICompatible  /chat/completions: DeepSeek, OpenAI, Gemini's and local servers' compatible endpoints
  Anthropic         /v1/messages: Anthropic, and providers that offer that format
Scripted is a fake model for tests: it answers from a script, by the request's tag.

A key is read from the environment when a request is sent. It is never stored on the adapter,
written to the ledger or left in an error message.

ask_json() is what the brain uses: it sends the request, reads the JSON, runs the caller's check and,
when the answer is empty, not JSON or wrong, sends the exact problems back and asks again, up to a
limit. JSON mode makes an answer valid JSON; it does not make it fit, and it can come back empty.
"""
from __future__ import annotations
import base64, http.client, json, os, threading, time, urllib.error, urllib.request
from dataclasses import dataclass, field
from typing import Callable

IMAGE_TOKENS = 1500        # allowance for one picture when estimating a request (an assumption, not a measurement)
CHARS_PER_TOKEN = 3        # low on purpose: the estimate should come out above the real count


class ModelError(Exception):
    """The provider refused, or answered in a shape the adapter does not know."""


class Unread(ModelError):
    """An answer was written, or may have been, and could not be read. used: what the provider counted, if it said."""
    used: Reply | None = None


class NotSent(ModelError):
    """Nothing left this machine, so nothing can have been charged."""


class OverBudget(Exception):
    """The next request could pass the spending limit, so it was not sent."""


class GaveUp(Exception):
    """The model's answers stayed wrong after every allowed try."""
    def __init__(self, tag: str, problems: list[str]):
        super().__init__(f"{tag}: still wrong after every try: " + "; ".join(problems[:5]))
        self.tag, self.problems = tag, problems


@dataclass
class Request:
    system: str
    turns: list[dict]                       # {"role": "user" | "assistant", "parts": [{"text": ...} | {"image": path}]}
    want: str = "json"                      # "text", "json" or "tool"
    tool: dict | None = None                # {"name", "description", "schema"} when want is "tool"
    max_tokens: int = 2000
    tag: str = ""                           # which step asked, for the ledger and for scripted answers

    def images(self) -> list[str]:
        return [p["image"] for t in self.turns for p in t["parts"] if "image" in p]

    def text(self) -> str:
        return self.system + "\n" + "\n".join(p["text"] for t in self.turns for p in t["parts"] if "text" in p)


@dataclass
class Reply:
    text: str = ""
    data: dict | None = None                # a tool's arguments
    tokens_in: int | None = None
    tokens_out: int | None = None


def user(*parts) -> dict:
    """A user turn: strings are text, {"image": path} is a picture."""
    return {"role": "user", "parts": [{"text": p} if isinstance(p, str) else p for p in parts]}


def estimate(req: Request) -> int:
    return (len(req.text()) + (len(json.dumps(req.tool, ensure_ascii=False)) if req.tool else 0)) // CHARS_PER_TOKEN + IMAGE_TOKENS * len(req.images()) + 50


def _scrub(text: str, *secrets: str | None) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "[key]")
    return text


def http_post(url: str, headers: dict, body: dict, timeout: float = 120.0) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={**headers, "content-type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ModelError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}") from None
    except urllib.error.URLError as e:                               # no connection: nobody has the question
        raise ModelError(f"no usable answer from {url.split('/')[2]}: {e}") from None
    except (OSError, http.client.HTTPException, ValueError) as e:    # it broke off while the answer was awaited or read
        raise Unread(f"no usable answer from {url.split('/')[2]}: {type(e).__name__}: {e}") from None


def _picture(path: str) -> tuple[str, str]:
    kind = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(os.path.splitext(path)[1].lower())
    if not kind:
        raise ModelError(f"{path}: a picture must be PNG, JPEG or WebP")
    with open(path, "rb") as f:
        return kind, base64.b64encode(f.read()).decode()


class _Adapter:
    COUNTS = ("prompt_tokens", "completion_tokens")                  # what the provider calls the tokens in and out

    def __init__(self, model: str, base_url: str, key_env: str | None, price: tuple[float, float] = (0.0, 0.0),
                 extra: dict | None = None, transport: Callable = http_post):
        self.name, self.base_url, self.key_env, self.price = model, base_url.rstrip("/"), key_env, price
        self.extra, self.transport = extra or {}, transport          # extra: provider-only body fields, such as a thinking switch

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name!r}, key from ${self.key_env})"

    def _key(self) -> str | None:
        if not self.key_env:
            return None                                              # a local model needs none
        key = os.environ.get(self.key_env, "").strip()
        if not key:
            raise NotSent(f"the environment has no {self.key_env}: set it, never put a key in a file")
        return key

    def send(self, req: Request) -> Reply:
        key = self._key()
        url, headers, body = self._build(req, key)
        try:
            r = self.transport(url, headers, body)
        except ModelError as e:
            raise type(e)(_scrub(str(e), key)) from None
        except (KeyError, IndexError, TypeError, ValueError) as e:
            raise Unread(_scrub(f"{self.name}: no usable answer ({type(e).__name__}: {e})", key)) from None
        try:
            return self._read(r)
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
            err = Unread(_scrub(f"{self.name}: unexpected answer shape ({type(e).__name__}: {e})", key))
            u = r.get("usage") if isinstance(r, dict) else None
            tin, tout = (u.get(k) if isinstance(u, dict) and isinstance(u.get(k), int) else None for k in self.COUNTS)
            err.used = Reply("", None, tin, tout)
            raise err from None


class OpenAICompatible(_Adapter):
    """Chat Completions. DeepSeek: OpenAICompatible("deepseek-flash", "https://api.deepseek.com", "DEEPSEEK_API_KEY")."""

    def _build(self, req, key):
        def content(parts):
            if all("text" in p for p in parts):
                return "\n".join(p["text"] for p in parts)           # plain text: every compatible server takes it
            out = []
            for p in parts:
                if "text" in p:
                    out.append({"type": "text", "text": p["text"]})
                else:
                    kind, data = _picture(p["image"])
                    out.append({"type": "image_url", "image_url": {"url": f"data:{kind};base64,{data}"}})
            return out
        body = {"model": self.name, "max_tokens": req.max_tokens,
                "messages": [{"role": "system", "content": req.system}] + [{"role": t["role"], "content": content(t["parts"])} for t in req.turns]}
        if req.want == "json":
            body["response_format"] = {"type": "json_object"}        # the prompt must also say "JSON": ask_json's prompts do
        if req.want == "tool":
            body["tools"] = [{"type": "function", "function": {"name": req.tool["name"], "description": req.tool.get("description", ""), "parameters": req.tool["schema"]}}]
            body["tool_choice"] = {"type": "function", "function": {"name": req.tool["name"]}}
        return self.base_url + "/chat/completions", ({"authorization": f"Bearer {key}"} if key else {}), {**body, **self.extra}

    def _read(self, r):
        m, u = r["choices"][0]["message"], r.get("usage") or {}
        calls = m.get("tool_calls") or []
        text, data = m.get("content") or "", None
        if calls:
            args = calls[0]["function"]["arguments"] or "{}"
            try:
                data = json.loads(args) if isinstance(args, str) else args
            except ValueError:                                       # cut off or malformed: an answer to send back, like any text that is no JSON
                text = args
        if isinstance(text, list):
            text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
        return Reply(text, data, u.get("prompt_tokens"), u.get("completion_tokens"))


class Anthropic(_Adapter):
    """The Messages API. It has no JSON switch: the prompt asks for JSON, and ask_json reads it out of the text."""
    COUNTS = ("input_tokens", "output_tokens")

    def __init__(self, model: str, base_url: str = "https://api.anthropic.com", key_env: str | None = "ANTHROPIC_API_KEY", **kw):
        super().__init__(model, base_url, key_env, **kw)

    def _build(self, req, key):
        def content(parts):
            out = []
            for p in parts:
                if "text" in p:
                    out.append({"type": "text", "text": p["text"]})
                else:
                    kind, data = _picture(p["image"])
                    out.append({"type": "image", "source": {"type": "base64", "media_type": kind, "data": data}})
            return out
        body = {"model": self.name, "max_tokens": req.max_tokens, "system": req.system,
                "messages": [{"role": t["role"], "content": content(t["parts"])} for t in req.turns]}
        if req.want == "tool":
            body["tools"] = [{"name": req.tool["name"], "description": req.tool.get("description", ""), "input_schema": req.tool["schema"]}]
            body["tool_choice"] = {"type": "tool", "name": req.tool["name"]}
        headers = {"anthropic-version": "2023-06-01", **({"x-api-key": key} if key else {})}
        return self.base_url + "/v1/messages", headers, {**body, **self.extra}

    def _read(self, r):
        text = "".join(b.get("text", "") for b in r["content"] if b.get("type") == "text")
        tools = [b["input"] for b in r["content"] if b.get("type") == "tool_use"]
        u = r.get("usage") or {}
        return Reply(text, tools[0] if tools else None, u.get("input_tokens"), u.get("output_tokens"))


class Scripted:
    """A fake model. script: {tag: [answer, ...]} given out in order, or one function(request) -> answer.
    An answer is text, a dict (sent as JSON), an Exception (raised, as a crash or a dead line would be)
    or a function of the request. Every request is kept in .requests."""

    def __init__(self, script, name: str = "scripted", price: tuple[float, float] = (0.0, 0.0)):
        self.script, self.name, self.price = script, name, price
        self.requests: list[Request] = []
        self._lock = threading.Lock()

    def send(self, req: Request) -> Reply:
        with self._lock:
            self.requests.append(req)
            if callable(self.script):
                a = self.script(req)
            else:
                left = self.script.get(req.tag)
                if not left:
                    raise ModelError(f"the script has no answer left for {req.tag!r}")
                a = left.pop(0)
        if callable(a):
            a = a(req)
        if isinstance(a, BaseException):
            raise a
        text = a if isinstance(a, str) else json.dumps(a)
        if req.want == "tool" and not isinstance(a, str):
            return Reply("", a, len(req.text()) // 4, len(text) // 4)
        return Reply(text, None, len(req.text()) // 4 + 1000 * len(req.images()), len(text) // 4)


class Meter:
    """Counts tokens and money, and refuses a request that could pass a limit.

    Before a request it sets aside the most the request can cost (its estimated input and all of
    max_tokens as output); after it, the real count replaces that. Requests running side by side
    therefore cannot pass the limit together. Every request is a line in the ledger file, and a new
    Meter on the same file starts from what was already spent. A provider that reports no usage is
    charged the estimate."""

    def __init__(self, path: str | None = None, limit_usd: float = 0.0, max_calls: int = 10_000):
        self.path, self.limit_usd, self.max_calls = path, limit_usd, max_calls
        self.spent = self.held = 0.0
        self.calls = self.tokens_in = self.tokens_out = 0
        self._lock = threading.Lock()
        if path and os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                rows = f.read().splitlines()
            for i, line in enumerate(rows, 1):
                try:
                    r = json.loads(line)
                    self.spent += r["usd"]; self.calls += 1; self.tokens_in += r["in"]; self.tokens_out += r["out"]
                except (ValueError, KeyError, TypeError):
                    if i < len(rows):
                        raise ValueError(f"{path}, line {i} cannot be read: mend it or take it out") from None
                    if limit_usd > 0:                       # a run that died while it wrote this line
                        raise OverBudget(f"{path} is cut off in its last line, so the cost of one request is not known: mend that line first") from None
                    self.calls += 1
                    with open(path, "a", encoding="utf-8") as f:
                        f.seek(0, os.SEEK_END)
                        f.truncate(f.tell() - len(line.encode("utf-8")))
                        f.write(json.dumps({"at": "-", "tag": "-", "model": "-", "in": 0, "out": 0, "usd": 0.0, "ok": False, "note": "this line was cut off"}) + "\n")

    @staticmethod
    def cost(model, tokens_in: int, tokens_out: int) -> float:
        return (tokens_in * model.price[0] + tokens_out * model.price[1]) / 1e6

    def reserve(self, model, req: Request) -> float:
        worst = self.cost(model, estimate(req), req.max_tokens)
        with self._lock:
            if self.calls >= self.max_calls:
                raise OverBudget(f"{self.calls} requests made; the limit is {self.max_calls}")
            if self.spent + self.held + worst > self.limit_usd + 1e-12:
                raise OverBudget(f"{req.tag}: could cost ${worst:.4f}; ${self.spent + self.held:.4f} of the ${self.limit_usd:g} limit is spent or set aside")
            self.held += worst
            self.calls += 1
        return worst

    def release(self, worst: float) -> None:
        """Give back what was set aside for a request that was never sent."""
        with self._lock:
            self.held -= worst
            self.calls -= 1

    def settle(self, model, req: Request, worst: float, reply: Reply | None, ok: bool, note: str = "") -> None:
        tin = reply.tokens_in if reply and reply.tokens_in is not None else estimate(req)
        tout = reply.tokens_out if reply and reply.tokens_out is not None else ((len(reply.text) + (len(json.dumps(reply.data, ensure_ascii=False)) if reply.data is not None else 0)) // CHARS_PER_TOKEN if reply else 0)
        usd = self.cost(model, tin, tout)
        with self._lock:
            self.held -= worst
            self.spent += usd; self.tokens_in += tin; self.tokens_out += tout
            if self.path:
                os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tag": req.tag, "model": model.name, "in": tin, "out": tout,
                                        "usd": round(usd, 6), "ok": ok, "note": note[:200]}) + "\n")


def ask(model, meter: Meter, req: Request) -> Reply:
    worst = meter.reserve(model, req)
    try:
        reply = model.send(req)
    except NotSent:
        meter.release(worst)
        raise
    except ModelError as e:          # sent: its input is counted as spent, and what was written, or the most that can have been
        used = (getattr(e, "used", None) or Reply()) if isinstance(e, Unread) else None
        if used and used.tokens_out is None:
            used = Reply("", None, used.tokens_in, req.max_tokens)
        meter.settle(model, req, worst, used, False, type(e).__name__)
        raise
    except BaseException as e:                     # it broke off, and nobody knows how much was written
        if not getattr(e, "sent", True):
            meter.release(worst)
            raise
        meter.settle(model, req, worst, Reply("", None, None, req.max_tokens), False, type(e).__name__)
        raise
    meter.settle(model, req, worst, reply, True)
    return reply


def read_json(text: str) -> dict | None:
    """The first JSON object in a text, whether or not it is fenced or has words around it."""
    i = text.find("{")
    while i >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(text[i:])
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
        i = text.find("{", i + 1)
    return None


def faults(answer, check: Callable[[dict], list[str]]) -> list[str]:
    """What check finds wrong. A field of a kind the check did not think of is a fault too."""
    try:
        return check(answer)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError) as e:
        return [f"the answer has the wrong shape: {type(e).__name__}: {e}"]


def ask_json(model, meter: Meter, req: Request, check: Callable[[dict], list[str]], tries: int = 3) -> dict:
    """Ask until check(answer) finds nothing wrong, at most `tries` times. Each new try shows the model
    its own answer and the exact problems, and asks for the whole object again."""
    turns, problems = list(req.turns), ["no answer"]
    for n in range(tries):
        r = Request(req.system, turns, req.want, req.tool, req.max_tokens, req.tag)
        reply = ask(model, meter, r)
        obj = reply.data if reply.data is not None else read_json(reply.text)
        if not isinstance(obj, dict):
            problems = ["the answer was empty" if reply.data is None and not reply.text.strip() else "the answer was not a JSON object"]
        else:
            problems = faults(obj, check)
            if not problems:
                return obj
        said = reply.text.strip() or (json.dumps(reply.data) if reply.data is not None else "(nothing)")
        turns = turns + [{"role": "assistant", "parts": [{"text": said[:6000]}]},
                         user("That answer cannot be used:\n" + "\n".join(f"- {p}" for p in problems[:12]) +
                              "\nSend the whole JSON object again with these fixed. Change nothing else. Only JSON.")]
    raise GaveUp(req.tag, problems)
