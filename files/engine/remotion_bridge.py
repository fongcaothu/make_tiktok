#!/usr/bin/env python3
"""Optional bridge from the V1 application to the isolated Remotion engine."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path
from typing import Callable


REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_ROOT = REPO_ROOT / "remotion-v2"
ENGINE_SCRIPT = ENGINE_ROOT / "scripts" / "render-manifest.mjs"
PREFERRED_NODE = Path("/opt/homebrew/opt/node@22/bin/node")


def find_node() -> str:
    if PREFERRED_NODE.is_file():
        return str(PREFERRED_NODE)
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Không tìm thấy Node.js để chạy Remotion")
    return node


def engine_command(*args: str) -> list[str]:
    if not ENGINE_SCRIPT.is_file():
        raise RuntimeError(f"Remotion engine chưa được cài tại {ENGINE_ROOT}")
    return [find_node(), str(ENGINE_SCRIPT), *args]


def check_engine() -> None:
    """Wake and verify Remotion only after the workspace asks for it."""
    subprocess.run(
        engine_command("--check"),
        cwd=ENGINE_ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def render_manifest(manifest: str | Path, output: str | Path) -> Path:
    """Render one explicit manifest without changing V1's default ffmpeg path."""
    manifest_path = Path(manifest).expanduser().resolve()
    output_path = Path(output).expanduser().resolve()
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy manifest: {manifest_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        engine_command(
            "--manifest",
            str(manifest_path),
            "--out",
            str(output_path),
        ),
        cwd=ENGINE_ROOT,
        check=True,
    )
    return output_path


def render_manifest_streaming(
    manifest: str | Path,
    output: str | Path,
    on_process: Callable[[subprocess.Popen[str]], None] | None = None,
    on_line: Callable[[str], None] | None = None,
) -> Path:
    """Render while exposing the process to V1's progress/cancel lifecycle."""
    manifest_path = Path(manifest).expanduser().resolve()
    output_path = Path(output).expanduser().resolve()
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy manifest: {manifest_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        engine_command(
            "--manifest",
            str(manifest_path),
            "--out",
            str(output_path),
        ),
        cwd=ENGINE_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="ignore",
        bufsize=1,
        start_new_session=True,
    )
    if on_process:
        on_process(proc)
    assert proc.stdout is not None
    for raw in proc.stdout:
        line = raw.rstrip()
        if line and on_line:
            on_line(line)
    code = proc.wait()
    if code:
        raise subprocess.CalledProcessError(code, proc.args)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Gọi Remotion engine tùy chọn từ V1")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(render_manifest(args.manifest, args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
