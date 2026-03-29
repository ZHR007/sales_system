import glob
import json
import os
import subprocess
import sys
import threading
from pathlib import Path


def find_real_server() -> str:
    env_path = os.environ.get("PENCIL_REAL_SERVER")
    if env_path and Path(env_path).exists():
        return env_path
    matches = glob.glob(
        r"C:\Users\PC\.trae\extensions\highagency.pencildev-*-universal\out\mcp-server-windows-x64.exe"
    )
    if not matches:
        raise FileNotFoundError("Cannot find Pencil MCP server executable.")
    matches.sort(key=lambda p: Path(p).stat().st_mtime, reverse=True)
    return matches[0]


def read_message(stream):
    headers = {}
    while True:
        line = stream.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        key, value = line.decode("utf-8").split(":", 1)
        headers[key.strip().lower()] = value.strip()
    length = int(headers["content-length"])
    body = stream.read(length)
    if not body:
        return None
    return json.loads(body.decode("utf-8"))


def write_message(stream, payload):
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    stream.write(header)
    stream.write(body)
    stream.flush()


def patch_tools_list(message):
    result = message.get("result")
    if not isinstance(result, dict):
        return message
    tools = result.get("tools")
    if not isinstance(tools, list):
        return message
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        if tool.get("name") != "get_style_guide_tags":
            continue
        input_schema = tool.get("inputSchema")
        if not isinstance(input_schema, dict):
            tool["inputSchema"] = {"type": "object", "properties": {}}
            continue
        if input_schema.get("type") == "object" and "properties" not in input_schema:
            input_schema["properties"] = {}
    return message


def forward_client_to_server(src, dst):
    try:
        while True:
            message = read_message(src)
            if message is None:
                break
            write_message(dst, message)
    finally:
        try:
            dst.close()
        except Exception:
            pass


def forward_server_to_client(src, dst):
    try:
        while True:
            message = read_message(src)
            if message is None:
                break
            write_message(dst, patch_tools_list(message))
    finally:
        try:
            dst.close()
        except Exception:
            pass


def forward_stderr(src, dst):
    for chunk in iter(lambda: src.read(4096), b""):
        if not chunk:
            break
        dst.buffer.write(chunk)
        dst.flush()


def main():
    real_server = find_real_server()
    proc = subprocess.Popen(
        [real_server],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    t1 = threading.Thread(
        target=forward_client_to_server,
        args=(sys.stdin.buffer, proc.stdin),
    )
    t2 = threading.Thread(
        target=forward_server_to_client,
        args=(proc.stdout, sys.stdout.buffer),
    )
    t3 = threading.Thread(
        target=forward_stderr,
        args=(proc.stderr, sys.stderr),
    )
    t1.start()
    t2.start()
    t3.start()
    proc.wait()
    t1.join(timeout=1)
    t2.join(timeout=1)
    t3.join(timeout=1)


if __name__ == "__main__":
    main()
