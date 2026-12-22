#!/usr/bin/env python3
"""Call one Microsoft Copilot Studio MCP tool through its local stdio bridge."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path


def mcp_subprocess_environment() -> dict[str, str]:
    """Preserve the host environment while ensuring Windows system launchers are resolvable."""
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


class McpClient:
    def __init__(self) -> None:
        npx_command = "npx.cmd" if os.name == "nt" else "npx"
        self.server = subprocess.Popen(
            [npx_command, "-y", "@microsoft/copilot-studio-mcp@latest"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
            env=mcp_subprocess_environment(),
        )
        if self.server.stdin is None or self.server.stdout is None or self.server.stderr is None:
            raise RuntimeError("Could not open Copilot Studio MCP process streams.")
        self.next_id = 1
        threading.Thread(target=self._relay_errors, daemon=True).start()

    def _relay_errors(self) -> None:
        assert self.server.stderr is not None
        for line in self.server.stderr:
            sys.stderr.write(line)

    def send(self, message: dict) -> None:
        assert self.server.stdin is not None
        self.server.stdin.write(json.dumps(message) + "\n")
        self.server.stdin.flush()

    def request(self, method: str, params: dict) -> dict:
        assert self.server.stdout is not None
        request_id = self.next_id
        self.next_id += 1
        self.send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        for line in self.server.stdout:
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

    def close(self) -> None:
        self.server.terminate()
        try:
            self.server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.server.kill()


def main() -> None:
    if len(sys.argv) not in {2, 3}:
        raise RuntimeError("Usage: python copilot_mcp_call.py <tool-name> [json-arguments]")
    tool_name = sys.argv[1]
    arguments = json.loads(sys.argv[2]) if len(sys.argv) == 3 else {}
    if not isinstance(arguments, dict):
        raise RuntimeError("Tool arguments must be a JSON object.")

    client = McpClient()
    try:
        client.request("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "supplier-risk-provisioner", "version": "0.1.0"},
        })
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        catalog = client.request("tools/list", {})
        available_tools = {tool["name"] for tool in catalog.get("tools", [])}
        if tool_name not in available_tools:
            raise RuntimeError(f"MCP tool '{tool_name}' is not available in the current bridge state.")
        result = client.request("tools/call", {"name": tool_name, "arguments": arguments})
        print(json.dumps(result, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
