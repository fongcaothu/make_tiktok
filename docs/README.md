# Tài liệu — bản đồ

Tách ra từ `CLAUDE.md` ngày 2026-09-03. Trước đó tất cả nằm trong một file
**335 KB / 5.460 dòng**, mà file đó được nạp vào context **mỗi phiên làm việc**.

Mục lục và bốn luật cốt lõi vẫn ở [`../CLAUDE.md`](../CLAUDE.md); luật vận hành
(cổng duyệt Telegram, quyền của Hermes) ở [`../AGENTS.md`](../AGENTS.md).

Thư mục ở đây **song ánh với thư mục code**:

| Thư mục tài liệu | Nói về code ở |
|---|---|
| [`system/`](system/) | toàn hệ thống — cài đặt, phụ thuộc, cách kiểm chứng |
| [`engine/`](engine/) | `files/engine/` — phần render **cố định** |
| [`webui/`](webui/) | `files/web/` — server web và frontend |
| [`automation/`](automation/) | `files/automation/` + `files/ingest/` — skill, có thể mở rộng |

## Đọc theo việc đang làm

- **Sắp sửa engine** → [`engine/pitfalls.md`](engine/pitfalls.md) trước đã.
  Mỗi dòng ở đó là một lỗi đã mất nhiều giờ để tìm ra.
- **Sửa timeline / bàn dựng** → [`webui/timeline.md`](webui/timeline.md)
- **Sửa lớp phủ (hook, chữ, b-roll)** → [`webui/overlays.md`](webui/overlays.md)
- **Sửa pipeline tự động** → [`automation/pipeline.md`](automation/pipeline.md)
- **Phân tích một video đối thủ** → [`automation/competitor-analysis.md`](automation/competitor-analysis.md)
- **Máy mới / thiếu tính năng** → [`system/setup-structure.md`](system/setup-structure.md)

## Quy ước

Mỗi file giữ nguyên văn phần tương ứng của `CLAUDE.md` cũ: **số đo thật, lỗi đã
sụp, và lý do**. Đừng rút gọn chúng thành lời khuyên chung chung — giá trị nằm ở
con số và ở câu chuyện vì sao cách kia sai.
