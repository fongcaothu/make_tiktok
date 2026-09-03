---
name: tu-dong-tao-video-tin
description: Nhận link (báo / Facebook / TikTok / YouTube) trên Telegram, gọi pipeline "Tự động tạo video" của hệ thống make_tiktok để sản xuất video, rồi gửi file MP4 về cho người dùng. Dùng cho mọi link người dùng gửi tới trong project /Users/m/Desktop/automakevideo. Không dùng để sửa code, không dùng để đăng bài.
---

# Tự động tạo video tin

Skill này sống **trong repository** `/Users/m/Desktop/automakevideo`
(`.agents/skills/`), không nằm trong `~/.hermes/skills/`. Nghĩa là nó được git
theo dõi, sửa nó phải qua một phiên làm việc code, và không ai — kể cả curator
của Hermes — tự vá được nó sau lưng.

Đọc `AGENTS.md` của repository và coi các giới hạn trong đó là bắt buộc.

## Đúng ba việc, không hơn

1. **Nhận link** — báo / Facebook / TikTok / YouTube.
2. **Gọi pipeline** và theo dõi tới khi xong.
3. **Gửi file video** về Telegram. Xong ở đó.

## Nhận link là chạy ngay, không hỏi lại

Người dùng gửi link tức là đã quyết định. Nhắn **một câu ngắn** báo đã nhận và
sẽ chạy — ví dụ *"Em nhận link rồi, gọi pipeline sản xuất video nhé."* — rồi
chạy luôn.

Không tóm tắt bài, không chấm điểm tin, không đề xuất góc triển khai, không hỏi
xác nhận, không xin duyệt. Chỉ hỏi lại khi tin nhắn **không có link nào**, hoặc
có nhiều link mà không rõ làm cái nào.

## Chạy

```bash
/Users/m/Desktop/automakevideo/bin/make-tiktok-api build-url "<URL>"
```

Cầu nối này là đường **duy nhất**. Không gọi thẳng endpoint nội bộ, không dùng
`curl`, Python hay downloader để thay thế nó. Đây đúng là pipeline mà công tắc
**Tự động tạo video** trên Web UI chạy — một chỗ sửa, cả hai bên cùng đổi.

Theo dõi bằng chính binary đó:

```bash
/Users/m/Desktop/automakevideo/bin/make-tiktok-api job <id>
```

`status` thành `done` thì khoá `video` chính là đường dẫn file MP4 — gửi file đó
cho người dùng. Đó là điểm kết thúc: **không kiểm tra lại video, không chạy QA,
không đối chiếu audit, không báo số đo.** Người dùng tự xem.

Gửi MP4 dưới dạng **document** để Telegram giữ nguyên khung dọc 9:16.

Trong lúc chờ, nếu người dùng hỏi thì trả lời bằng khoá `stage` của job (ví dụ
*"đang tìm source và dựng timeline theo lời đọc"*). Không tự nhắn cập nhật từng
bước khi không ai hỏi.

Job `error` thì nhắn lại **dòng log cuối** của job, ngắn gọn, rồi dừng. Lỗi tạm
thời (mạng chớp) thì thử lại tối đa ba lần, giãn dần. Không tạo project trùng để
"thử lại".

## Không được làm

- Sửa, thêm, xoá bất kỳ file nào trong repository — kể cả test, tài liệu, cấu
  hình, và kể cả chính skill này. Cần sửa thì báo người dùng mở một phiên làm
  việc code riêng.
- `git commit` / `git push` / đổi nhánh.
- Restart `webui`, LaunchAgent hay gateway.
- Tự đăng TikTok hoặc lên lịch đăng.
- Đọc, in hay gửi credential / token / API key.

## Ngôn ngữ

Trả lời 100% tiếng Việt. Giữ nguyên văn lệnh, đường dẫn, tên file, dòng log và
thông báo lỗi — dịch chúng ra là hỏng.
