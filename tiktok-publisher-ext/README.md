# TikTok Publisher cho make_tiktok

Extension nội bộ dùng Chrome Profile đang đăng nhập TikTok để đưa các MP4 do
`make_tiktok` tạo lên TikTok Studio. Bản đầu là `manual_control`: mỗi video có
**Đăng lịch** và **Đăng luôn**; chưa tự upload chỉ vì đã đến khung giờ.

Bot Telegram cũng có thể phát lệnh. Sau khi người dùng xác nhận lấy caption từ
Hook, worker dựng video và bot gửi lại hai nút **Đặt lịch** / **Đăng luôn**.
Lệnh được ghi vào đúng publish job bằng token riêng; extension kiểm tra mỗi 30
giây, tự thực thi khi đúng tài khoản đang Connected và hiện tiến độ trong popup.

## Cài đặt

1. Chạy server đúng cổng: `python3 files/web/webui.py --port 8799`.
2. Ghi lại dòng `TikTok extension: ma ket noi 123456` trong Terminal.
3. Mở `chrome://extensions`, bật **Developer mode**.
4. Chọn **Load unpacked** và chọn thư mục `tiktok-publisher-ext` này.
5. Bấm biểu tượng extension, nhập mã 6 số và bấm **Kết nối**.
6. Bấm **Connect**. Extension mở TikTok Studio; tự đăng nhập TikTok nếu cần.
7. Khi extension đọc được nick, bấm **Gắn nick này** để xác nhận Chrome Profile.

Chấm xanh chỉ xuất hiện khi localhost hoạt động, TikTok Studio đang đăng nhập và
nick vừa đọc khớp nick đã gắn. Mỗi Chrome Profile nên dùng cho đúng một nick.

## Quyền debugger

Chrome hiển thị cảnh báo vì extension dùng DevTools Protocol để gọi
`DOM.setFileInputFiles`. Đây là cách chọn file local thật; JavaScript trang web
không thể tự gán đường dẫn vào `input[type=file]`. Extension chỉ attach vào tab
TikTok trong lúc chọn MP4 rồi detach ngay.

## An toàn vận hành

- Extension không đọc hoặc lưu cookie, mật khẩu hay token TikTok.
- Không vượt CAPTCHA/2FA. Các trường hợp không chắc chắn chuyển sang **Cần kiểm
  tra thủ công** để tránh đăng hai lần.
- TikTok có thể đổi DOM. Mọi selector nằm trong `content.js`; nếu nút/ô lịch đổi,
  cập nhật adapter và kiểm thử lại trước khi dùng.
- Thử trước bằng một video không quan trọng và chế độ riêng tư của tài khoản.
