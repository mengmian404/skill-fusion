"""Optional loopback-only adapter for two existing GGUF models. Never download or install."""
from __future__ import annotations

from contextlib import contextmanager
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import tempfile
import time

import fusion as f
from fusion import need


def validate(path):
    need(path.stat().st_size <= 16384, "expected a small local profile")
    data = f.load(path)
    need(isinstance(data, dict) and set(data) <= {"server", "server_sha256", "models", "max_calls",
         "max_tokens", "timeout"}, "invalid local model profile")
    for key, low, high in (("max_calls", 1, 240), ("max_tokens", 64, 4096), ("timeout", 1, 300)):
        if key in data:
            need(type(data[key]) is int and low <= data[key] <= high, f"{key} must be in {low}..{high}")
    binary = Path(data["server"])
    need(binary.is_absolute() and binary.name in {"llama-server", "llama-server.exe"}
         and binary.is_file() and f.file_hash(binary) == data["server_sha256"],
         "check the trusted llama-server path and digest")
    models = data["models"]
    need(isinstance(models, list) and len(models) == 2, "local mode uses two models")
    for m in models:
        need(isinstance(m, dict) and set(m) == {"model", "gguf", "gpu_layers"}
             and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,100}", m["model"]), "invalid local model")
        file = Path(m["gguf"])
        need(file.is_absolute() and file.suffix.casefold() == ".gguf" and file.is_file(),
             "provide an existing local GGUF file")
        need(type(m["gpu_layers"]) is int and 0 <= m["gpu_layers"] <= 999, "invalid gpu_layers")
    one, two = (Path(m["gguf"]) for m in models)
    need(models[0]["model"].casefold() != models[1]["model"].casefold() and not one.samefile(two)
         and (one.stat().st_size != two.stat().st_size or f.file_hash(one) != f.file_hash(two)),
         "use two different models, not aliases or copies")
    return binary, models, {k:data[k] for k in ("max_calls","max_tokens","timeout") if k in data}


def ready(proc, port, token, model):
    for _ in range(120):
        need(proc.poll() is None, "local model failed to start; check server build and memory")
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
        try:
            c.request("GET", "/v1/models", headers={"Authorization":"Bearer " + token})
            r = c.getresponse()
            if r.status == 200:
                need(json.loads(r.read(65536))["data"][0]["id"] == model, "unexpected local server")
                return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            c.close()
        time.sleep(0.25)
    raise ValueError("local model startup timeout")


@contextmanager
def local_profile():
    """Only explicit --local uses this fixed, user-managed config. No paths from a project."""
    path = Path.home()/".config/skill-rsi/local.json"
    need(path.is_file(), "local profile unavailable; use host trials or configure existing GGUF models")
    exe, models, cfg = validate(path)
    cfg["reviewers"] = []
    with tempfile.TemporaryDirectory(prefix="rsi-local-") as wd:
        key, profile = Path(wd)/"key", Path(wd)/"profile.json"
        token = secrets.token_hex(24)
        key.write_text(token,encoding="ascii")
        key_env = "RSI_"+secrets.token_hex(10).upper()+"_API_KEY"
        env = {k:v for k,v in os.environ.items() if k.upper() in
               {"SYSTEMROOT","WINDIR","COMSPEC","TEMP","TMP","TMPDIR","PATH","LANG","SYSTEMDRIVE"}}
        processes = []
        try:
            for m in models:
                with socket.socket() as sock:
                    sock.bind(("127.0.0.1",0))
                    port = sock.getsockname()[1]
                args = [exe, "-m",m["gguf"], "-a",m["model"], "--host","127.0.0.1", "--port",str(port),
                        "-ngl",str(m["gpu_layers"]), "-c","4608", "-np","1", "--no-ui", "--no-mmproj",
                        "--no-slots", "--api-key-file",key, "--no-warmup", "--cache-ram","0",
                        "--seed","428", "-t","6", "--log-disable"]
                proc = subprocess.Popen(args, cwd=exe.parent, env=env, stdin=subprocess.DEVNULL,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                processes.append(proc)
                ready(proc, port, token, m["model"])
                cfg["reviewers"].append(dict(base_url=f"http://127.0.0.1:{port}/v1",model=m["model"],
                                             api_key_env=key_env))
            os.environ[key_env] = token
            f.write(profile, cfg)
            yield profile
        finally:
            os.environ.pop(key_env,None)
            for proc in processes:
                if proc.poll() is None:
                    proc.terminate()
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
