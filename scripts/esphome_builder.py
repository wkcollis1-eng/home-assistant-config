#!/usr/bin/env python3
"""Call the ESPHome Device Builder's MCP endpoint - read, validate and compile ONLY.

Device Builder 1.28.1 (bundled in the ESPHome add-on 2026.11.x) serves an MCP
server at /api/mcp with 21 tools, including `install` (an OTA flash with no
undo) and `set_secret` / `get_config secrets.yaml`. The endpoint takes no token;
it trusts any request from the host's loopback. This wrapper is the gate: an
ALLOWLIST, so a tool a later builder version adds is refused until someone
reads it and adds it here. Flashing stays Bill's act (R12). Every refusal
happens before any network call.

    python scripts/esphome_builder.py --list
    python scripts/esphome_builder.py list_devices
    python scripts/esphome_builder.py validate_config configuration=ups-monitor.yaml tail_lines=200
    python scripts/esphome_builder.py compile configuration=ups-monitor.yaml --wait
    python scripts/esphome_builder.py --self-test

Arguments are key=value; a value that parses as JSON (200, true, {...}) is sent
as JSON, anything else as a string. Exit: 0 ok, 1 the tool reported an error,
2 refused here, 3 transport or server failure (says which, R8).

Route: `ssh ha-host` (see docs/off-host-access.md), a login shell for the `ha`
CLI, the add-on's ingress port read fresh on every call (it is assigned by the
Supervisor, never hard-coded), then curl to 127.0.0.1:<port>/api/mcp.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

ADDON = "5c53de3b_esphome"
SERVER_NAME = "ESPHome Device Builder"
TESTED_VERSIONS = {"1.28.1"}  # serverInfo.version this wrapper was proven against
SSH = os.environ.get("ESPHOME_BUILDER_SSH", "ssh")
HOST = os.environ.get("ESPHOME_BUILDER_HOST", "ha-host")

READ = {
    "list_devices",
    "get_config",
    "get_config_components",
    "list_automations",
    "get_available_automations",
    "list_secret_names",
    "search_components",
    "get_component",
    "search_boards",
    "get_automation_docs",
    "get_job",
}
BUILD = {"validate_config", "compile"}
ALLOWED = READ | BUILD
REFUSED = {
    "install": "flashes a device (no undo) - Bill installs from the Device Builder UI (R12)",
    "set_secret": "writes secrets.yaml, an overwrite is unrecoverable",
    "update_config": "writes device YAML - edit the file under esphome/ and validate instead",
    "add_component": "writes device YAML",
    "create_device": "writes a new device YAML",
    "upsert_automation": "writes device YAML",
    "delete_automation": "writes device YAML",
    "cancel_job": "could cancel an install Bill started in the UI",
}
TERMINAL = {"completed", "failed", "cancelled"}  # models/firmware.py JobStatus, 1.28.1
_CONFIG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.ya?ml$")
_SECRETS = {"secrets.yaml", "secrets.yml"}

REMOTE = r"""
info=$(ha apps info %(addon)s --raw-json) || { echo "ha apps info failed" >&2; exit 90; }
set -- $(printf '%%s' "$info" | jq -r '.data.state, .data.ingress_port')
[ "$1" = started ] || { echo "add-on %(addon)s is '$1', not started" >&2; exit 91; }
curl -s -m %(timeout)d -w '\n%%{http_code}' -X POST -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' -H 'MCP-Protocol-Version: 2025-06-18' \
  --data-binary @- "http://127.0.0.1:$2/api/mcp" <<'__MCP_BODY__'
%(body)s
__MCP_BODY__
"""


class Refused(Exception):
    """The wrapper will not send this call."""


class TransportError(Exception):
    """The call did not get a JSON-RPC answer."""


def check_call(tool: str, args: dict) -> None:
    """Raise Refused unless *tool* with *args* is safe to send. No I/O."""
    if tool in REFUSED:
        raise Refused(f"{tool}: {REFUSED[tool]}")
    if tool not in ALLOWED:
        raise Refused(
            f"{tool}: not on the allowlist (read it in the builder source first)"
        )
    for key, value in args.items():
        if key == "configuration":
            if not isinstance(value, str) or not _CONFIG_RE.match(value):
                raise Refused(
                    f"configuration={value!r}: a bare device YAML filename only"
                )
            if value.lower() in _SECRETS:
                raise Refused("secrets.yaml: its values would enter the conversation")


def rpc(method: str, params: dict | None = None, timeout: int = 60) -> dict:
    """One JSON-RPC request over ssh; returns the 'result' object."""
    body = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    )
    script = REMOTE % {"addon": ADDON, "timeout": timeout, "body": body}
    try:
        # Bytes, not text=True: Windows text mode turns \n into \r\n on stdin and
        # the remote bash then fails on '$\r' (2026-12-10, first live run).
        p = subprocess.run(
            [SSH, HOST, "bash", "-l", "-s"],
            input=script.encode("utf-8"),
            capture_output=True,
            timeout=timeout + 30,
        )
    except FileNotFoundError as err:
        raise TransportError(f"ssh not found ({SSH}): {err}") from err
    except subprocess.TimeoutExpired as err:
        raise TransportError(
            f"ssh {HOST} did not return within {timeout + 30} s"
        ) from err
    out, err = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    if p.returncode != 0:
        raise TransportError(f"ssh {HOST} exit {p.returncode}: {err.strip()[:300]}")
    text, _, code = out.rstrip("\n").rpartition("\n")
    if code != "200":
        raise TransportError(f"/api/mcp HTTP {code or '?'}: {text[:300]}")
    try:
        reply = json.loads(text)
    except ValueError as err:
        raise TransportError(f"/api/mcp sent non-JSON: {text[:300]}") from err
    if "error" in reply:
        raise TransportError(f"{method}: JSON-RPC error {reply['error']}")
    return reply["result"]


def server_check() -> str:
    """Confirm the endpoint is the Device Builder; WARN on an untested version."""
    info = rpc(
        "initialize",
        {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "esphome_builder.py", "version": "1"},
        },
    )["serverInfo"]
    if info.get("name") != SERVER_NAME:
        raise TransportError(f"endpoint is {info.get('name')!r}, not {SERVER_NAME!r}")
    if info.get("version") not in TESTED_VERSIONS:
        print(
            f"WARN  Device Builder {info.get('version')} is not a tested version "
            f"({', '.join(sorted(TESTED_VERSIONS))}): re-read api/mcp/tools.py for "
            "changed tool behaviour, then add it to TESTED_VERSIONS",
            file=sys.stderr,
        )
    return info.get("version", "?")


def call(tool: str, args: dict, timeout: int = 60) -> tuple[bool, str]:
    """(is_error, text) of one tools/call. check_call runs first, always."""
    check_call(tool, args)
    res = rpc("tools/call", {"name": tool, "arguments": args}, timeout=timeout)
    text = "\n".join(
        c.get("text", "") for c in res.get("content", []) if c.get("type") == "text"
    )
    return bool(res.get("isError")), text


def wait_job(job_id: str, tail: int, limit: int) -> tuple[bool, str]:
    """Poll get_job until a terminal status; (is_error, last report)."""
    deadline = time.monotonic() + limit
    while True:
        err, text = call("get_job", {"job_id": job_id, "tail_lines": tail})
        status = json.loads(text).get("status") if not err else None
        if err or status in TERMINAL:
            return err or status != "completed", text
        if time.monotonic() > deadline:
            return (
                True,
                f"job {job_id} still {status} after {limit} s; poll get_job job_id={job_id}",
            )
        time.sleep(10)


def parse_args(items: list[str]) -> dict:
    """key=value pairs; JSON-parsable values go as JSON."""
    out = {}
    for item in items:
        key, sep, raw = item.partition("=")
        if not sep or not key:
            raise Refused(f"argument {item!r}: expected key=value")
        try:
            out[key] = json.loads(raw)
        except ValueError:
            out[key] = raw
    return out


def self_test() -> int:
    """Both directions, offline: every risky call refused before transport; allowed ones not."""
    global rpc  # noqa: PLW0603 - swap the transport for a tripwire

    def tripwire(*_a, **_k):
        raise TransportError("TRANSPORT REACHED")

    real, rpc = rpc, tripwire
    # Hard-coded, NOT read from REFUSED: a list derived from the table under test
    # cannot fail. 2026-12-10, R13: the first version built it from REFUSED, and a
    # fault copy with install moved to the allowlist still read SELF-TEST PASSED.
    must_refuse = [
        "install",
        "set_secret",
        "update_config",
        "add_component",
        "create_device",
        "upsert_automation",
        "delete_automation",
        "cancel_job",
    ]
    bad = [(t, {"configuration": "x.yaml"}) for t in must_refuse] + [
        ("some_future_tool", {}),
        ("get_config", {"configuration": "secrets.yaml"}),
        ("get_config", {"configuration": "SECRETS.YML"}),
        ("validate_config", {"configuration": "../secrets.yaml"}),
        ("compile", {"configuration": "sub/dir.yaml"}),
    ]
    good = [
        ("list_devices", {}),
        ("validate_config", {"configuration": "ups-monitor.yaml"}),
        ("compile", {"configuration": "battery-bank-monitor.yaml"}),
    ]
    fails = 0
    for tool, args in bad:
        try:
            call(tool, args)
            ok, why = False, "sent"
        except Refused as r:
            ok, why = True, str(r)
        except TransportError as t:
            ok, why = False, str(t)
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  refuse {tool} {args}: {why}")
    for tool, args in good:
        try:
            call(tool, args)
            ok, why = False, "returned without transport"
        except TransportError as t:
            ok, why = str(t) == "TRANSPORT REACHED", str(t)
        except Refused as r:
            ok, why = False, f"wrongly refused: {r}"
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  allow  {tool} {args}: {why}")
    rpc = real
    print(
        f"SELF-TEST {'PASSED' if not fails else 'FAILED'}: {len(bad) + len(good)} cases, {fails} failed"
    )
    return 0 if not fails else 1


def main(argv: list[str]) -> int:
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    if argv[0] == "--self-test":
        return self_test()
    try:
        if argv[0] == "--list":
            version = server_check()
            tools = rpc("tools/list")["tools"]
            print(
                f"Device Builder {version}: {len(tools)} tools, {len(ALLOWED)} allowed here"
            )
            for t in tools:
                mark = "allowed" if t["name"] in ALLOWED else "REFUSED"
                print(f"  {mark:8} {t['name']}: {t['description'][:90]}")
            return 0
        wait = "--wait" in argv
        rest = [a for a in argv[1:] if a != "--wait"]
        tool, args = argv[0], parse_args(rest)
        tail = (
            args.pop("tail_lines", 60) if tool == "compile" else 60
        )  # compile takes none
        check_call(tool, args)
        server_check()
        timeout = 330 if tool == "validate_config" else 60
        err, text = call(tool, args, timeout=timeout)
        if wait and tool == "compile" and not err:
            err, text = wait_job(json.loads(text)["job_id"], tail, 1800)
        print(text)
        return 1 if err else 0
    except Refused as r:
        print(f"REFUSED  {r}", file=sys.stderr)
        return 2
    except TransportError as t:
        print(f"TRANSPORT  {t}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
