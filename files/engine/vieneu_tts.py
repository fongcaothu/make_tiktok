#!/usr/bin/env python3
"""Runner nho cho VieNeu-TTS v3 Turbo.

WebUI chay bang Python he thong (chi stdlib), con VieNeu nam trong venv rieng.
File nay duoc goi bang interpreter cua venv do de hai moi truong khong lan nhau.
"""

import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    # Import sau khi parse de loi thieu package hien ro tu subprocess.
    from vieneu import Vieneu

    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    tts = Vieneu(mode="v3turbo", backend="onnx", precision="int8")
    try:
        print(f"Loading VieNeu v3 Turbo (ONNX int8) | voice={args.voice}", flush=True)
        audio = tts.infer(args.text, voice=args.voice)
        tts.save(audio, str(output))
        print(f"Saved to {output}", flush=True)
    finally:
        tts.close()


if __name__ == "__main__":
    main()
