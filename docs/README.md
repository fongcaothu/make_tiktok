# Tài liệu — bản đồ

Mục lục và năm luật cốt lõi ở [`../CLAUDE.md`](../CLAUDE.md); luật vận hành
(Telegram, quyền của Hermes) ở [`../AGENTS.md`](../AGENTS.md).

Thư mục ở đây **song ánh với thư mục code**:

| Thư mục tài liệu | Nói về code ở |
|---|---|
| [`system/`](system/) | toàn hệ thống — cài đặt, phụ thuộc, cách kiểm chứng |
| [`engine/`](engine/) | `files/engine/` — phần render **cố định** |
| [`webui/`](webui/) | `files/web/` — server web và frontend |
| [`automation/`](automation/) | `files/automation/` + `files/ingest/` — skill, có thể mở rộng |

## Đọc theo việc đang làm

- **Sắp sửa engine** → [`engine/pitfalls.md`](engine/pitfalls.md) trước đã.
- **Sửa timeline / bàn dựng** → [`webui/timeline.md`](webui/timeline.md)
- **Sửa lớp phủ (hook, chữ, b-roll)** → [`webui/overlays.md`](webui/overlays.md)
- **Sửa pipeline tự động** → [`automation/pipeline.md`](automation/pipeline.md)
- **Phân tích một video đối thủ** → [`automation/competitor-analysis.md`](automation/competitor-analysis.md)
- **Máy mới / thiếu tính năng** → [`system/setup-structure.md`](system/setup-structure.md)

## Quy ước

Giữ luật, bất biến, tên hàm, hằng số, ngưỡng và mục "đừng làm lại" kèm một câu
lý do. Không ghi lịch sử, ngày tháng, nhật ký debug hay bảng số đo — những thứ
đó ở git log.
