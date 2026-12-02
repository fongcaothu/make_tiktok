# Engine — quy ước tên file và `_plan.json`

## Tên file trong folder nguồn

`collect()` (`make_tiktok.py`) phân loại theo tiền tố, chỉ nhặt file
`ext in IMG_EXT | VID_EXT`, không quét thư mục con:

| tiền tố | vai trò |
|---|---|
| `hook*` | thẻ tiêu đề vài giây đầu |
| `nguon*` | vạch "Theo: …" + logo, phủ suốt video |
| `bg*` | ảnh nền thay viền blur |
| `voice*` / `music*` | giọng đọc / nhạc nền |
| còn lại | source (ảnh/video) |

- Video xuất **phải có `_tiktok`** trong tên (`safe_stem()` tự thêm), không thì
  lần sau bị nhặt làm cảnh.
- File bị thay/xoá chuyển vào `_*_backup/` tương ứng, không xoá hẳn.

| thư mục con | chứa |
|---|---|
| `_broll/` | ảnh layer B-roll |
| `_text/` | PNG thẻ chữ, sinh lại mỗi lần render |
| `_hook_backup/` `_nguon_backup/` `_bg_backup/` `_music_backup/` `_voice_backup/` `_src_backup/` | bản cũ |
| `_facebook/` | hồ sơ phân tích bài Facebook (JSON) |

JSON nằm thẳng trong folder (engine không thấy):

| file | chứa | mất thì |
|---|---|---|
| `_plan.json` | timeline | mất bố cục |
| `_voice_timeline.json` | mốc từng câu giọng đọc | phân tích lại được |
| `_hints.json` | gợi ý biên tập + ✓/✕ | mất công duyệt |
| `_src_alt.json` | `alt` của từng file tải về | ảnh mới không ghép được đúng đoạn lời |

`content_data.txt` có khoá `[VOICE_MARKS]` — một dòng JSON các đoạn AI đánh dấu
để lên hình (xem [`../automation/sources-editing.md`](../automation/sources-editing.md)).

## `_plan.json`

Khoá: `scenes[]` (`src`, `dur`, `motion`, `in`, `align`, `tr` — chuyển cảnh đi
**vào** cảnh đó), `hook`, `nguon`, `voice[]`, `music[]`, `music_auto`,
`broll[]`, `text[]` (hai mảng cuối có `lane`), `layers`
(`{"src": {"off": true}}` — mắt/khoá).

Cảnh `need: true`, `src: ""` là ô "cần thêm source"; `/api/render` chặn.

**Ghi tự động**: mỗi `redraw()` hẹn 700 ms rồi POST `/api/plan-save`;
`pagehide` bắn nốt bằng `navigator.sendBeacon`. Cố ý **không** ghi khi:

- `PLAN` rỗng — `load_plan()` coi plan rỗng là hỏng, ghi vào là xoá clip cũ;
- chỉ mở folder xem (`drawAll()` không gọi `redraw()`).

Đổi folder: `select()` gọi `flushPlan()` **trước** khi đổi `cur`.
