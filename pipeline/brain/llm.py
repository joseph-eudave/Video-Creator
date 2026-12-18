"""LLM backends for the brain. Claude first, local Ollama as fallback.

claude-cli  `claude -p` (Claude Code, headless) using this PC's own Claude login. No key in the repo.
claude-sdk  the Claude API through the official `anthropic` package: ANTHROPIC_API_KEY, or the key saved in
            Settings > Brain (data/secrets/api-keys.json, not in git).
cloud       another cloud model behind an OpenAI-compatible API (OpenAI, OpenRouter, Gemini, Groq, DeepSeek, Mistral,
            or any such address), with its key saved the same way.
lmstudio    LM Studio's local server (OpenAI-compatible, default http://127.0.0.1:1234; Bionic uses it too).
ollama      http://localhost:11434 (offline / over budget fallback).

Every call asks for JSON and returns the parsed object.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from . import schemas


class LLMError(RuntimeError):
    pass


LAST_USAGE: dict = {}


def _usage_metric(**fields):
    """One line per model call in data/metrics.jsonl (M7 cost tracking); never breaks a call."""
    try:
        import time
        from pathlib import Path
        f = Path(__file__).resolve().parents[2] / "data" / "metrics.jsonl"
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a", encoding="utf-8") as h:
            h.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": "llm", **fields}) + "\n")
    except OSError:
        pass


def extract_json(text: str):
    """The first JSON object or array in a model reply (tolerates ``` fences and prose)."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        if start < 0:
            continue
        depth, q, esc = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if q:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    q = False
            elif ch == '"':
                q = True
            elif ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    return json.loads(text[start:i + 1])
    raise LLMError("no JSON in reply: " + text[:300])


class QuotaError(LLMError):
    """Claude said its usage limit is reached: stop writing and resume later instead of failing every lesson."""


QUOTA_RE = re.compile(r"usage limit|limit reached|rate.?limit|quota|out of (extra )?usage|credit balance|resets? at"
                      r"|hit your [\w\- ]{0,30}limit|resets \d", re.I)


# The brain only writes text: it never needs to read files, run commands or browse. Prompts can carry text
# from outside (YouTube comments in the inbox, web research), so the CLI runs with every tool switched off
# and no MCP servers, from an empty temporary folder. Anything a comment says can then only change the
# reply text, which the owner approves before it is posted.
CLI_LOCKDOWN = ["--tools", "", "--strict-mcp-config", "--no-session-persistence"]


# Variables that would make `claude -p` bill an API key or a cloud account instead of the owner's Claude plan
# (the claude-cli backend is the plan; the paid API is claude-sdk, which the owner picks on purpose).
CLI_PAID_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
                "CLAUDE_CODE_USE_FOUNDRY")


def cli_env(env: dict | None = None) -> dict:
    """The environment for `claude -p`: this process's, without the paid-API variables."""
    return {k: v for k, v in (os.environ if env is None else env).items() if k.upper() not in CLI_PAID_ENV}


def _claude_cli(prompt: str, system: str, model: str | None, timeout: int, schema: dict | None = None) -> str:
    exe = shutil.which("claude")
    if not exe:
        raise LLMError("claude CLI not found")
    cmd = [exe, "-p", *CLI_LOCKDOWN, "--output-format", "json", "--append-system-prompt", system]
    if model:
        cmd += ["--model", model]
    if schema:
        cmd += ["--json-schema", json.dumps(cli_safe(schema), separators=(",", ":"))]
    import tempfile
    with tempfile.TemporaryDirectory(prefix="vc-brain-") as cwd:     # no repo CLAUDE.md, hooks or .mcp.json
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, cwd=cwd, env=cli_env())
    if r.returncode != 0:
        why = (r.stderr or "").strip()
        try:                                        # with --output-format json the reason is in stdout
            why = why or str(json.loads(r.stdout).get("result") or "")
        except Exception:
            why = why or (r.stdout or "").strip()[-400:]
        if QUOTA_RE.search(why):
            raise QuotaError(f"claude usage limit: {why[-300:]}")
        raise LLMError(f"claude exited {r.returncode}: {why[-400:] or '(no message; try running claude in a terminal)'}")
    try:
        data = json.loads(r.stdout)
        if data.get("is_error"):
            if QUOTA_RE.search(str(data.get("result"))):
                raise QuotaError(f"claude usage limit: {data.get('result')}")
            raise LLMError(f"claude: {data.get('result')}")
        u = data.get("usage") or {}
        LAST_USAGE.update(cost_usd=data.get("total_cost_usd"), input_tokens=u.get("input_tokens"),
                          output_tokens=u.get("output_tokens"), cache_read=u.get("cache_read_input_tokens"))
        if data.get("structured_output") is not None:     # --json-schema puts the checked object here
            return json.dumps(data["structured_output"], ensure_ascii=False)
        return data.get("result", "")
    except json.JSONDecodeError:
        return r.stdout


def _claude_sdk(prompt: str, system: str, model: str | None, timeout: int, schema: dict | None = None) -> str:
    """The Claude API through the official SDK, with ANTHROPIC_API_KEY or the key saved in Settings > Brain."""
    key = _api_key("anthropic")
    if not key:
        raise LLMError("no Claude API key (Settings > Brain > Cloud AI API, or ANTHROPIC_API_KEY)")
    try:
        import anthropic
    except ImportError as e:
        raise LLMError("anthropic package not installed (Health > Install)") from e
    client = anthropic.Anthropic(api_key=key, timeout=timeout)
    msg = client.messages.create(model=model or "claude-sonnet-5-5", max_tokens=8000, system=system,
                                 messages=[{"role": "user", "content": prompt}])
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def _ollama(prompt: str, system: str, model: str | None, timeout: int, schema: dict | None = None) -> str:
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    body = json.dumps({"model": model or "qwen3:8b", "stream": False, "format": schema or "json",
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                       "options": {"temperature": 0.6}}).encode()
    req = urllib.request.Request(host + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())["message"]["content"]
    except OSError as e:
        raise LLMError(f"ollama unreachable at {host}: {e}") from e


LMSTUDIO_DEFAULT = "http://127.0.0.1:1234"
LMSTUDIO = {"host": None,                   # set from brain.lmstudio_host by Brain(); LMSTUDIO_HOST env wins
            "thinking": False}               # brain.lmstudio_thinking: off sends reasoning_effort "none"


def lms_exe() -> str | None:
    """LM Studio's command-line tool: on PATH, else in ~/.lmstudio/bin."""
    found = shutil.which("lms")
    if found:
        return found
    for name in ("lms.exe", "lms"):
        p = Path.home() / ".lmstudio" / "bin" / name
        if p.exists():
            return str(p)
    return None


def release_lmstudio(log=print, run=None) -> list[str]:
    """Unload the LM Studio models this process used for writing, so the voice model and Blender get the 8 GB
    GPU (LM Studio keeps a model loaded for an hour; qwen3.5-9b holds ~6.5 GB). Only models this process called:
    a model the owner opened in LM Studio and this run never used stays loaded. Returns the models unloaded."""
    used = sorted(LMSTUDIO.get("used") or [])
    exe = lms_exe() if used else None
    if not used or not exe:
        return []
    run = run or subprocess.run
    done = []
    for m in used:
        try:
            r = run([exe, "unload", m], capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                done.append(m)
        except (OSError, subprocess.SubprocessError):
            pass
    LMSTUDIO["used"] = set()
    if done:
        log(f"LM Studio: unloaded {', '.join(done)} to free the GPU for the build")
    return done


def normalize_lmstudio_host(h: str | None) -> str:
    """The server root as people paste it: 'localhost:1235', 'http://localhost:1235/v1/' -> 'http://localhost:1235'."""
    h = str(h or "").strip().rstrip("/")
    if h and "://" not in h:
        h = "http://" + h
    if h.lower().endswith("/v1"):
        h = h[:-3].rstrip("/")
    return h


def lmstudio_host() -> str:
    return normalize_lmstudio_host(os.environ.get("LMSTUDIO_HOST") or LMSTUDIO["host"]) or LMSTUDIO_DEFAULT


def _lms_error(e: Exception) -> str:
    """LM Studio's own words for a refused request (it explains a 400: no model loaded, unknown model...)."""
    if isinstance(e, urllib.error.HTTPError):
        try:
            body = json.loads(e.read() or b"{}")
            msg = (body.get("error") or {}).get("message") if isinstance(body.get("error"), dict) else body.get("error")
        except (ValueError, OSError, AttributeError):
            msg = None
        return f"LM Studio says: {msg}" if msg else f"HTTP {e.code} {e.reason}"
    return str(e)


def lmstudio_models(host: str | None = None, timeout: int = 5) -> list[str]:
    """Model ids LM Studio's local server offers (LM Studio, or Bionic using LM Studio for inference)."""
    host = normalize_lmstudio_host(host) or lmstudio_host()
    try:
        with urllib.request.urlopen(host + "/v1/models", timeout=timeout) as resp:
            data = json.loads(resp.read()).get("data", [])
    except (OSError, ValueError) as e:
        raise LLMError(f"LM Studio server unreachable at {host}: {e} (start it in LM Studio: Developer > "
                       f"Start server, or `lms server start`)") from e
    return [m["id"] for m in data if isinstance(m, dict) and m.get("id") and "embed" not in m["id"].lower()]


def _ran_on(data) -> bool:
    try:
        return data["choices"][0].get("finish_reason") == "length"
    except (KeyError, IndexError, TypeError, AttributeError):
        return False


def _lms_post(host: str, body: dict, timeout: int) -> dict:
    req = urllib.request.Request(host + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def _lmstudio(prompt: str, system: str, model: str | None, timeout: int, schema: dict | None = None) -> str:
    """LM Studio's OpenAI-compatible server. No tools are ever sent: the brain only gets text in, JSON out."""
    host = lmstudio_host()
    if not model:
        found = lmstudio_models(host)
        if not found:
            raise LLMError(f"LM Studio at {host} has no model loaded; load one in LM Studio first")
        model = found[0]
    # a cap on the reply: a small model can fall into a loop inside its JSON and would otherwise run until the
    # timeout (seen: 10 min, then "unreachable"). Real replies are under ~1,300 tokens.
    cap = int(LMSTUDIO.get("max_tokens") or 4000)
    body = {"model": model, "temperature": 0.6, "stream": False, "max_tokens": cap,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    if schema:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "reply", "schema": schema}}
    if not LMSTUDIO.get("thinking"):
        # Thinking models (Qwen 3.5) otherwise spend ~8000 hidden tokens per reply: 7 min instead of about 1.
        body["reasoning_effort"] = "none"
    try:
        data = _lms_post(host, body, timeout)
    except urllib.error.HTTPError as e:                 # reached, but refused: pass on LM Studio's reason
        why = _lms_error(e)
        if e.code == 400 and "reasoning_effort" in body:  # an older server or model that refuses the option
            body.pop("reasoning_effort")
            try:
                data = _lms_post(host, body, timeout)
            except urllib.error.HTTPError as e2:
                raise LLMError(f"LM Studio at {host} refused the request (model {model}): {_lms_error(e2)}") from e2
            except OSError as e2:
                raise LLMError(f"LM Studio unreachable at {host}: {e2}") from e2
        else:
            raise LLMError(f"LM Studio at {host} refused the request (model {model}): {why}") from e
    except (TimeoutError, socket.timeout) as e:
        raise LLMError(f"LM Studio at {host} did not answer within {timeout}s (model {model} may have run on; "
                       f"replies are capped at {cap} tokens, brain.lmstudio_max_tokens)") from e
    except OSError as e:
        if "timed out" in str(e):
            raise LLMError(f"LM Studio at {host} did not answer within {timeout}s (model {model})") from e
        raise LLMError(f"LM Studio unreachable at {host}: {e}") from e
    if _ran_on(data):                                   # cut at the cap: once more, cooler, before giving up
        body["temperature"] = 0.2
        try:
            data = _lms_post(host, body, timeout)
        except OSError as e:
            raise LLMError(f"LM Studio at {host}: the reply ran past {cap} tokens, and the retry failed ({e})") from e
        if _ran_on(data):
            raise LLMError(f"LM Studio: model {model} ran past {cap} tokens twice (a loop in its reply); "
                           "try another model or raise brain.lmstudio_max_tokens")
    try:
        u = data.get("usage") or {}
        LAST_USAGE.update({k: u[k] for k in ("prompt_tokens", "completion_tokens") if k in u})
        LMSTUDIO.setdefault("used", set()).add(model)     # release_lmstudio() frees it before GPU stages
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        raise LLMError(f"LM Studio: unexpected reply {str(data)[:200]}") from e


CLOUD_BASES = {"openai": "https://api.openai.com/v1", "openrouter": "https://openrouter.ai/api/v1",
               "gemini": "https://generativelanguage.googleapis.com/v1beta/openai", "groq": "https://api.groq.com/openai/v1",
               "deepseek": "https://api.deepseek.com/v1", "mistral": "https://api.mistral.ai/v1"}
CLOUD = {"provider": None, "base_url": None,   # set from brain.cloud by Brain(); Anthropic goes through claude-sdk
         "key": None, "key_for": None}           # a key typed in Settings but not saved: the GUI's Test button only


def _api_key(provider: str) -> str | None:
    from core import apikeys
    return CLOUD["key"] if CLOUD.get("key") and CLOUD.get("key_for") == provider else apikeys.get(provider)


def _cloud(prompt: str, system: str, model: str | None, timeout: int, schema: dict | None = None) -> str:
    """A cloud model behind an OpenAI-compatible API (OpenAI, OpenRouter, Gemini, Groq, DeepSeek, Mistral or another
    such server). Text in, JSON out: no tools are ever sent. Claude keys use claude-sdk, the official SDK."""
    provider = CLOUD["provider"]
    if not provider or provider == "anthropic":
        raise LLMError("no OpenAI-compatible cloud API chosen (Settings > Brain > Cloud AI API)")
    base = (CLOUD["base_url"] if provider == "custom" else CLOUD_BASES.get(provider)) or ""
    key = _api_key(provider)
    if not base or not key or not model:
        raise LLMError(f"cloud API {provider}: " + ("no address" if not base else "no API key" if not key else "no model set"))
    body = {"model": model, "temperature": 0.6, "stream": False,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    if schema and provider in ("openai", "openrouter"):
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "reply", "schema": schema}}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise LLMError(f"cloud API {provider} refused the request (model {model}): "
                       f"{_lms_error(e).replace('LM Studio says', 'it says')}") from e
    except OSError as e:
        raise LLMError(f"cloud API {provider} unreachable: {e}") from e
    try:
        u = data.get("usage") or {}
        LAST_USAGE.update({k: u[k] for k in ("prompt_tokens", "completion_tokens") if k in u})
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        raise LLMError(f"cloud API {provider}: unexpected reply {str(data)[:200]}") from e


def cli_safe(schema):
    """The schema without regex patterns: on Windows claude may be a .cmd file, and cmd.exe treats ^ | < > & %
    specially even inside the quoted argument. Patterns are still checked here, in schemas.problems()."""
    if isinstance(schema, dict):
        return {k: cli_safe(v) for k, v in schema.items() if k != "pattern"}
    if isinstance(schema, list):
        return [cli_safe(v) for v in schema]
    return schema


BACKENDS = {"claude-cli": _claude_cli, "claude-sdk": _claude_sdk, "cloud": _cloud, "lmstudio": _lmstudio,
            "ollama": _ollama}


class Brain:
    """Tries the configured chain in order, e.g. claude-cli -> claude-sdk -> ollama."""

    def __init__(self, cfg: dict, role: str = "writer", log=print):
        b = cfg.get("brain", {})
        roles = b.get("roles", {})
        r = roles.get(role, {})
        self.chain = r.get("chain") or b.get("chain") or ["claude-cli", "claude-sdk", "ollama"]
        self.models = {**b.get("models", {}), **r.get("models", {})}
        LMSTUDIO["host"] = normalize_lmstudio_host(b.get("lmstudio_host")) or None
        LMSTUDIO["thinking"] = bool(b.get("lmstudio_thinking", False))
        LMSTUDIO["max_tokens"] = int(b.get("lmstudio_max_tokens") or 4000)
        cloud = b.get("cloud") or {}
        CLOUD.update(provider=cloud.get("provider") or None, base_url=cloud.get("base_url") or None)
        self.timeout = int(b.get("timeout_s", 600))
        self.structured = bool(b.get("structured_output", True))    # pass the schema to backends that take one
        self.log = log
        self.used = None
        self.role = role

    def ask_json(self, prompt: str, system: str, schema: dict | None = None):
        """One JSON object from the first backend that answers. With a schema, the reply is checked and a reply
        that doesn't fit gets one retry on the same backend with the exact problems; then the next backend."""
        errors = []
        for name in self.chain:
            fn = BACKENDS.get(name)
            if not fn:
                continue
            try:
                import time
                LAST_USAGE.clear()
                t0 = time.time()
                self.log(f"  brain: {self.role} -> {name} ({self.models.get(name) or 'default'}), {len(prompt)} chars")
                text = fn(prompt, system, self.models.get(name), self.timeout,
                          schema if (schema and self.structured) else None)
                self.used = name
                self.log(f"  brain: {self.role} answered in {time.time() - t0:.0f}s")
                _usage_metric(role=self.role, backend=name, model=self.models.get(name), seconds=round(time.time() - t0, 1),
                              prompt_chars=len(prompt), reply_chars=len(text or ""), **LAST_USAGE)
                data = extract_json(text)
                for note in schemas.mend(data) if schema else []:
                    self.log(f"  brain: {self.role} reply mended: {note}")
                bad = schemas.problems(data, schema) if schema else []
                if bad:
                    self.log(f"  brain: {self.role} reply doesn't fit ({bad[0]}); asking once more")
                    retry = (prompt + "\n\nYOUR PREVIOUS REPLY DID NOT FIT THE REQUIRED JSON:\n- " + "\n- ".join(bad)
                             + "\nReply again with the complete JSON object.")
                    data = extract_json(fn(retry, system, self.models.get(name), self.timeout,
                                           schema if self.structured else None))
                    for note in schemas.mend(data):
                        self.log(f"  brain: {self.role} reply mended: {note}")
                    bad = schemas.problems(data, schema)
                    if bad:
                        raise LLMError("reply still doesn't fit the schema: " + "; ".join(bad[:3]))
                return data
            except (LLMError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
                errors.append(f"{name}: {e}")
                self.log(f"brain: {name} failed, trying next ({str(e).splitlines()[0][:120]})")
        if any(e.startswith("claude-cli: claude usage limit") for e in errors):
            raise QuotaError("Claude usage limit reached and no other backend answered:\n  " + "\n  ".join(errors))
        raise LLMError("every backend failed:\n  " + "\n  ".join(errors))
