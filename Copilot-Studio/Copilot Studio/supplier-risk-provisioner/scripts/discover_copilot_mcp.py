#!/usr/bin/env python3
"""Discover the supported Copilot Studio MCP tool schema for the signed-in user."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path


def mcp_subprocess_environment() -> dict[str, str]:
    """Make Windows protocol launchers available even when the calling PATH is restricted."""
    environment = os.environ.copy()
    if os.name == "nt":
        system_root = next((value for key, value in environment.items() if key.lower() == "systemroot"), None)
        if system_root:
            system32 = str(Path(system_root) / "System32")
            if Path(system32).is_dir():
                path_key = next((key for key in environment if key.lower() == "path"), "PATH")
                current_path = environment.get(path_key, "")
                path_entries = current_path.split(os.pathsep) if current_path else []
                if system32.lower() not in {entry.lower() for entry in path_entries}:
                    environment[path_key] = system32 + (os.pathsep + current_path if current_path else "")
    return environment


def main() -> None:
    output_path = Path(sys.argv[1] if len(sys.argv) > 1 else "out/copilot-studio-mcp-catalog.json").resolve()
    npx_command = "npx.cmd" if os.name == "nt" else "npx"
    server = subprocess.Popen(
        [npx_command, "-y", "@microsoft/copilot-studio-mcp@latest"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1,
        env=mcp_subprocess_environment(),
    )
    if server.stdin is None or server.stdout is None or server.stderr is None:
        raise RuntimeError("Could not open Copilot Studio MCP process streams.")

    def relay_errors() -> None:
        for line in server.stderr:
            sys.stderr.write(line)

    threading.Thread(target=relay_errors, daemon=True).start()
    next_id = 1

    def send(message: dict) -> None:
        server.stdin.write(json.dumps(message) + "\n")
        server.stdin.flush()

    def request(method: str, params: dict) -> dict:
        nonlocal next_id
        request_id = next_id
        next_id += 1
        send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        for line in server.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if message.get("id") != request_id:
                continue
            if "error" in message:
                raise RuntimeError(json.dumps(message["error"]))
            return message.get("result", {})
        raise RuntimeError("Copilot Studio MCP process exited before responding.")

    try:
        initialized = request(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "supplier-risk-provisioner", "version": "0.1.0"},
            },
        )
        send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        tools = request("tools/list", {})
        catalog = {
            "discoveredAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "serverInfo": initialized.get("serverInfo"),
            "instructions": initialized.get("instructions"),
            "tools": tools.get("tools", []),
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
        print(f"Copilot Studio MCP catalog created: {output_path}")
        print("Tools discovered: " + ", ".join(tool["name"] for tool in catalog["tools"]))
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
