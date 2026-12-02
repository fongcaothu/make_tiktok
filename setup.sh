#!/usr/bin/env bash
# Cài make_tiktok lên máy mới: Linux, hoặc Windows qua WSL2 (Ubuntu).
# Chạy lại nhiều lần không sao — bước nào xong rồi thì bỏ qua.
#
#   ./setup.sh            cài mọi thứ
#   ./setup.sh --check    chỉ kiểm tra, không cài
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
VN="$ROOT/.vieneu-v3-turbo"
VIENEU_REPO="https://github.com/pnnbao97/VieNeu-TTS.git"
VIENEU_COMMIT="36c4b50"          # bản đã chạy thật với dự án này
CHECK_ONLY=0
[ "${1:-}" = "--check" ] && CHECK_ONLY=1

ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
die()  { printf '  \033[31m✗\033[0m %s\n' "$*"; exit 1; }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }

export PATH="$HOME/.local/bin:$PATH"

step "1. Công cụ hệ thống"
case "$(uname -s)" in
  Linux)  grep -qi microsoft /proc/version 2>/dev/null && ok "WSL2" || ok "Linux" ;;
  Darwin) ok "macOS" ;;
  *)      die "Chỉ hỗ trợ Linux, macOS, hoặc Windows qua WSL2." ;;
esac
for t in ffmpeg ffprobe git curl; do
  command -v "$t" >/dev/null || die "Thiếu $t. Ubuntu/WSL: sudo apt install -y ffmpeg git curl"
done
ok "ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}')"
if fc-list 2>/dev/null | grep -qi dejavu || [ "$(uname -s)" = Darwin ]; then
  ok "font dự phòng"
else
  warn "Nên cài font dự phòng: sudo apt install -y fonts-dejavu-core"
fi

step "2. uv (quản lý Python, không cần sudo)"
if ! command -v uv >/dev/null; then
  [ $CHECK_ONLY = 1 ] && die "Chưa có uv."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
ok "uv $(uv --version | awk '{print $2}')"

step "3. Python 3.14 cho server"
if ! uv python find 3.14 >/dev/null 2>&1; then
  [ $CHECK_ONLY = 1 ] && die "Chưa có Python 3.14."
  uv python install 3.14
fi
ok "Python $(uv run --no-project --python 3.14 python -c 'import platform;print(platform.python_version())')"

step "4. yt-dlp (tải nhạc/video từ link — tuỳ chọn)"
if command -v yt-dlp >/dev/null; then
  ok "yt-dlp $(yt-dlp --version)"
elif [ $CHECK_ONLY = 0 ]; then
  uv tool install yt-dlp && ok "đã cài yt-dlp"
else
  warn "Chưa có yt-dlp."
fi

step "5. Giọng đọc VieNeu v3 Turbo (~1 GB, chỉ tải lần đầu)"
if [ ! -d "$VN/src/.git" ]; then
  [ $CHECK_ONLY = 1 ] && die "Chưa cài VieNeu."
  mkdir -p "$VN"
  git clone "$VIENEU_REPO" "$VN/src"
  git -C "$VN/src" checkout -q "$VIENEU_COMMIT"
fi
ok "mã VieNeu ($(git -C "$VN/src" rev-parse --short HEAD))"

PY="$VN/src/.venv/bin/python"
if [ ! -x "$PY" ]; then
  [ $CHECK_ONLY = 1 ] && die "Chưa tạo venv VieNeu."
  # Python của venv nằm ngay trong .vieneu-v3-turbo/ để cả thư mục tự chứa.
  (cd "$VN/src" && UV_PYTHON_INSTALL_DIR="$VN/python" uv venv --python 3.12 --prompt vieneu .venv \
     && UV_PYTHON_INSTALL_DIR="$VN/python" uv pip install --python .venv/bin/python -e . pillow)
fi
"$PY" -c "import vieneu, PIL" || die "venv VieNeu hỏng — xoá $VN/src/.venv rồi chạy lại."
ok "venv VieNeu + Pillow"

export HF_HOME="$VN/huggingface" XDG_CACHE_HOME="$VN/cache" HF_HUB_DISABLE_TELEMETRY=1
if [ ! -d "$HF_HOME/hub/models--pnnbao-ump--VieNeu-TTS-v3-Turbo" ]; then
  [ $CHECK_ONLY = 1 ] && die "Chưa tải model giọng đọc."
  echo "  tải model..."
  "$PY" -c "from vieneu import Vieneu; Vieneu(mode='v3turbo', backend='onnx', precision='int8')"
fi
ok "model giọng đọc"

# Giọng clone riêng (nếu người chia sẻ dự án gửi kèm): voices/custom_voices.json
CUSTOM="$ROOT/voices/custom_voices.json"
if [ -f "$CUSTOM" ] && [ $CHECK_ONLY = 0 ]; then
  "$PY" - "$CUSTOM" "$VN/src/src/vieneu/assets/voices_v3_turbo.json" <<'EOF'
import json, sys
src, dst = sys.argv[1], sys.argv[2]
add = json.load(open(src, encoding="utf-8"))
cur = json.load(open(dst, encoding="utf-8"))
cur["presets"].update(add.get("presets", {}))
if add.get("default_voice"):
    cur["default_voice"] = add["default_voice"]
json.dump(cur, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"  ✓ thêm {len(add.get('presets', {}))} giọng clone")
EOF
fi

mkdir -p "$ROOT/Nhacnen"

step "Xong. Chạy:"
echo "  ./run.sh            rồi mở http://127.0.0.1:8799"
