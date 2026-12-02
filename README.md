# make_tiktok — dựng video tin tức dọc 1080×1920

Bàn dựng chạy trên máy: ảnh/video + giọng đọc + nhạc nền + lớp phủ thương hiệu →
video TikTok. Timeline nhiều layer, giọng đọc tiếng Việt offline (VieNeu), nhập
bài từ link báo/Facebook/TikTok/YouTube.

Chạy được trên **Linux**, **Windows qua WSL2**, và macOS.

## Cài đặt

### Windows: bật WSL2 trước

Mở **PowerShell (Run as administrator)**:

```powershell
wsl --install -d Ubuntu
```

Khởi động lại máy, mở **Ubuntu** từ menu Start, đặt tên và mật khẩu. Mọi lệnh
bên dưới gõ trong cửa sổ Ubuntu đó.

> Để dự án trong thư mục nhà của Ubuntu (`~/`), **không** để trong `/mnt/c/...` —
> ổ Windows qua WSL chậm hơn nhiều lần khi dựng video.

### Linux / WSL2

```bash
sudo apt update && sudo apt install -y ffmpeg git curl fonts-dejavu-core
git clone <link repo> make_tiktok
cd make_tiktok
./setup.sh
```

`setup.sh` tự cài: `uv`, Python 3.14, `yt-dlp`, giọng đọc VieNeu v3 Turbo cùng
model (~1 GB, chỉ tải lần đầu). Không cần sudo. Chạy lại bao nhiêu lần cũng được;
`./setup.sh --check` chỉ kiểm tra.

## Chạy

```bash
./run.sh
```

Mở trình duyệt (trên Windows cũng được) vào **http://127.0.0.1:8799**.
Dừng bằng `Ctrl+C`.

## Khoá AI (tuỳ chọn)

Không có khoá thì vẫn dựng video, đọc giọng, nhập bài bình thường; chỉ các nút
dùng AI bị khoá kèm lý do.

| Tính năng | Cách đặt |
|---|---|
| AI viết lại lời đọc + hook | `./run.sh --rewrite-provider gemini --gemini-key <khoá Gemini>` |
| Nghe/xem video Facebook, đối thủ | khoá OpenAI: `--api-key <khoá>` hoặc ghi vào `~/.openai_key` |
| Kiểm ảnh tìm trên mạng bằng vision | cần CLI `hermes` đã đăng nhập; không có thì báo `vision: off` và chạy tiếp |
| Tìm ảnh bằng Google | `./run.sh --google-key <khoá> --google-cx <id>` |
| Bài Facebook cần đăng nhập | `./run.sh --facebook-cookies cookies.txt` |

Danh sách cờ đầy đủ: [`docs/system/setup-structure.md`](docs/system/setup-structure.md).

## Khác biệt so với máy Mac

- **Tách nền ảnh b-roll** và **kiểm logo bằng OCR** dùng thư viện Vision của
  Apple — trên Linux/WSL nút tự khoá, phần còn lại không ảnh hưởng.
- **Xuất sang CapCut**: chỉ có trên macOS.
- Telegram bot, Hermes và đăng TikTok tự động (`AGENTS.md`) là cấu hình riêng
  của người dùng gốc, không cần cho bàn dựng.
- Giọng mặc định "Giọng nữ thánh thót" là giọng clone riêng; không có file
  `voices/custom_voices.json` thì app tự dùng giọng có sẵn đầu tiên của VieNeu.

## Cho người sửa code

Mục lục kỹ thuật ở [`CLAUDE.md`](CLAUDE.md), chi tiết trong [`docs/`](docs/).
Kiểm chứng:

```bash
for t in files/tests/test_*.py; do uv run --no-project --python 3.14 python "$t"; done
```
