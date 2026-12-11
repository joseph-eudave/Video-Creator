"""LLM backends for the brain. Claude first, local Ollama as fallback.

claude-cli  `claude -p` (Claude Code, headless) using this PC's own Claude login. No key in the repo.
claude-sdk  the `anthropic` package, only if ANTHROPIC_API_KEY is already set in the environment.
ollama      http://localhost:11434 (offline / over budget fallback).

Every call asks for JSON and returns the parsed object.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.request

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


QUOTA_RE = re.compile(r"usage limit|limit reached|rate.?limit|quota|out of (extra )?usage|credit balance|resets? at", re.I)


# The brain only writes text: it never needs to read files, run commands or browse. Prompts can carry text
# from outside (YouTube comments in the inbox, web research), so the CLI runs with every tool switched off
# and no MCP servers, from an empty temporary folder. Anything a comment says can then only change the
# reply text, which the owner approves before it is posted.
CLI_LOCKDOWN = ["--tools", "", "--strict-mcp-config", "--no-session-persistence"]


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
                           errors="replace", timeout=timeout, cwd=cwd)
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
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise LLMError("ANTHROPIC_API_KEY not set")
    try:
        import anthropic
    except ImportError as e:
        raise LLMError("anthropic package not installed") from e
    client = anthropic.Anthropic(timeout=timeout)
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


def cli_safe(schema):
    """The schema without regex patterns: on Windows claude may be a .cmd file, and cmd.exe treats ^ | < > & %
    specially even inside the quoted argument. Patterns are still checked here, in schemas.problems()."""
    if isinstance(schema, dict):
        return {k: cli_safe(v) for k, v in schema.items() if k != "pattern"}
    if isinstance(schema, list):
        return [cli_safe(v) for v in schema]
    return schema


BACKENDS = {"claude-cli": _claude_cli, "claude-sdk": _claude_sdk, "ollama": _ollama}


class Brain:
    """Tries the configured chain in order, e.g. claude-cli -> claude-sdk -> ollama."""

    def __init__(self, cfg: dict, role: str = "writer", log=print):
        b = cfg.get("brain", {})
        roles = b.get("roles", {})
        r = roles.get(role, {})
        self.chain = r.get("chain") or b.get("chain") or ["claude-cli", "claude-sdk", "ollama"]
        self.models = {**b.get("models", {}), **r.get("models", {})}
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
                bad = schemas.problems(data, schema) if schema else []
                if bad:
                    self.log(f"  brain: {self.role} reply doesn't fit ({bad[0]}); asking once more")
                    retry = (prompt + "\n\nYOUR PREVIOUS REPLY DID NOT FIT THE REQUIRED JSON:\n- " + "\n- ".join(bad)
                             + "\nReply again with the complete JSON object.")
                    data = extract_json(fn(retry, system, self.models.get(name), self.timeout,
                                           schema if self.structured else None))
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
