# Engine — quy ước tên file và `_plan.json`

> Tách ra từ `CLAUDE.md`. Mục lục: [`../../../CLAUDE.md`](../../../CLAUDE.md)

## Quy ước tên file trong thư mục nguồn

`collect()` trong `make_tiktok.py` phân loại **theo tiền tố tên file**:

| tiền tố | vai trò |
|---|---|
| `hook*` | thẻ tiêu đề, chỉ hiện vài giây đầu |
| `nguon*` | vạch "Theo: …" + logo, phủ suốt video |
| `bg*` | ảnh nền thay viền blur (tuỳ chọn) |
| `voice*` | giọng đọc |
| `music*` | nhạc nền |
| còn lại | source (ảnh/video) |

Thư mục con **không** được quét (`collect()` chỉ nhận file), nên đây là chỗ cất
mọi thứ không phải cảnh:

| thư mục | chứa gì |
|---|---|
| `_broll/` | ảnh của layer B-roll |
| `_text/` | PNG thẻ chữ, sinh lại mỗi lần render |
| `_hook_backup/` `_nguon_backup/` `_bg_backup/` `_music_backup/` `_voice_backup/` `_src_backup/` | bản cũ của file bị thay/xóa |
| `_facebook/` | hồ sơ phân tích bài Facebook — chỉ JSON, xem chương riêng |

Hai điều bắt buộc:

- Tên video xuất ra **phải chứa `_tiktok`**, nếu không lần render sau nó bị nhận
  nhầm thành source. `safe_stem()` trong `webui.py` tự thêm.
- File bị thay/xóa không xóa hẳn mà chuyển vào thư mục `_*_backup/` tương ứng.

Bốn file `.json` nằm thẳng trong folder, đều **vô hình với engine** vì
`collect()` chỉ nhặt file có `ext in IMG_EXT | VID_EXT`:

| file | chứa gì | mất thì sao |
|---|---|---|
| `_plan.json` | timeline | mất cả bố cục — xem ngay dưới |
| `_voice_timeline.json` | mốc từng câu của giọng đọc | dẫn xuất được, phân tích lại là có |
| `_hints.json` | gợi ý biên tập + trạng thái ✓/✕ | mất công duyệt |
| `_src_alt.json` | chú thích (`alt`) của từng file tải về | ảnh mới không còn ghép được với đúng đoạn lời đọc — xem chương "Kho chú thích" |

`content_data.txt` có thêm khoá `[VOICE_MARKS]` — một dòng JSON ghi những đoạn
AI đã đánh dấu để lên hình. Xem chương "Đoạn AI đánh dấu".

Hai file sau chỉ ra đời khi bấm nút **Gợi ý biên tập** — xem chương riêng.

Cảnh trong `scenes[]` có thể mang `need: true` và `src: ""` — ô "cần thêm
source" (xem chương riêng). Engine không render được ô đó; `/api/render` chặn.

`_plan.json` lưu timeline: `scenes[]` (src, dur, motion, in, align, và `tr` —
chuyển cảnh đi **vào** cảnh đó, xem chương "Chuyển cảnh"), `hook`,
`nguon`, `voice[]`, `music[]`, `music_auto`, `broll[]`, `text[]` (hai mảng cuối
mỗi clip có thêm `lane`), và `layers` — trạng thái mắt/khoá của từng layer
(`{"src": {"off": true}}`), xem mục "Cột nhãn layer".

**File này được ghi tự động, không phải chỉ lúc render.** Mỗi lần `redraw()`
chạy là web UI hẹn giờ 700 ms rồi POST `/api/plan-save`; đóng tab giữa chừng thì
`pagehide` bắn nốt bằng `navigator.sendBeacon`. Nhờ vậy tắt trình duyệt hay F5
xong mở lại folder vẫn còn nguyên b-roll, thẻ chữ, chỗ đặt clip.

Hai chỗ **cố ý không ghi**:

- chưa có cảnh nào (`PLAN` rỗng) — `load_plan()` coi plan rỗng là hỏng rồi tính
  lại từ đầu, ghi vào chỉ tổ xoá mất clip cũ
- chỉ mở folder lên xem (`drawAll()` không gọi `redraw()`) — bấm lướt qua chục
  folder không được đẻ ra chục file `_plan.json`

Đổi folder thì `select()` gọi `flushPlan()` **trước** khi đổi `cur`, nếu không
sửa đổi cuối cùng của folder cũ sẽ rơi mất.

---
