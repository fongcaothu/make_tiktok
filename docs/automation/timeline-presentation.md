# Timeline tự động và kiểm tra source

Sau khi voice và mốc câu sẵn sàng, `build_article_timeline()` công bố toàn bộ
Cảnh chính trống với `at`, `dur`, `claim` và `scene_id`. Việc đọc nội dung video
được hoãn đến sau mốc này trên đường import tự động. Bộ ghép báo trước khi
phân tích và sau khi chọn source cho từng cảnh.

`_automation_timeline.json` là nhật ký của một lần dựng: `run`, chuỗi `events`
có `seq`, snapshot `rows`, `scenes`, `assets`, `stage`, `voice_at`, `selected`. File được
thay nguyên tử; callback từ các luồng tìm source dùng chung lock. SSE đưa nhật
ký đến frontend, nên kết quả nhanh hơn nhịp polling vẫn được trình bày.

Snapshot SSE đầu tiên khi mở project chỉ là mốc hiện tại, kể cả job đang chạy;
không phát lại lịch sử. Chỉ sự kiện mới có `selected` từ quyết định chọn source
mới cho phép hiệu ứng bay; thay đổi snapshot hoặc sắp xếp lại không kích hoạt.
Frontend đọc các sự kiện mới, hiện skeleton/loading rồi chuyển thumbnail
từ thư viện vào cảnh. Đây là bản trình diễn kết quả thật, không thêm thời gian
chờ vào pipeline. Trong lúc trình diễn, autosave và các thao tác sửa bị khóa;
khi hết sự kiện, frontend nạp bản plan mới nhất. Đổi project hủy hàng đợi và
loại phản hồi muộn. Mở project đã hoàn thành không phát lại nhật ký cũ.
`prefers-reduced-motion` bỏ chuyển động bay.

## Source và kiểm tra chất lượng

- `layout_media()` dùng cho ghép ảnh loại clip ngoài bài; bộ xếp video gọi với
  `include_external_video=True` để vẫn nhận các clip vừa tải.
- `AUTO_PASS` và `PINNED` không dùng ngưỡng điểm từ khóa 3. Điểm từ khóa lưu
  theo chính asset được chọn, không lấy điểm tối đa của một ứng viên khác.
- Lấp cảnh thiếu chỉ dùng pool đã lọc trùng hình; phá lặp không thay các cảnh
  có nhãn ghép đạt hoặc đã chọn tay. Ảnh lấp chưa có chứng cứ giữ `NEEDS_REVIEW`.
- Quyết định bỏ tìm thêm dựa trên khoảng video đã được bộ xếp thực sự chọn,
  không suy ra từ tổng thời lượng file. Kết quả xếp được tái sử dụng trong lần
  dựng; khi tải thêm video thì không giữ các miễn trừ tìm ảnh theo cảnh cũ.
- Các block video được áp từ phải sang trái để việc tách một cảnh không làm
  lệch vị trí của block tiếp theo.

## Giao diện

Kéo thanh giữa Preview và Timeline để đổi chiều cao. Lớp trống tự thu gọn;
có thể mở riêng từng lớp. Nút Cảnh lớn đổi mật độ thumbnail. Cảnh rộng hiển
thị câu lời đọc; cảnh hẹp giữ hình rõ và đưa câu đầy đủ vào tooltip/inspector.
Giọng có vạch ranh giới câu. Nút Cần xem chuyển đến cảnh thiếu, cảnh được đánh
dấu xem lại hoặc cảnh dùng lặp. Nhãn Đã ghép chỉ nói source đã được gán,
không phải xác nhận nội dung đã được con người kiểm duyệt.

Kho Source có tìm kiếm và lọc Trong bài/Tìm thêm/Chưa dùng. Bấm source mở xem
trước; Thêm cảnh và Thay cảnh là hai thao tác riêng. Thay source giữ thời lượng
cảnh và từ chối video không đủ dài. Inspector ưu tiên câu lời đọc và nguồn
trước phần thông số; không thêm ô nhập thời gian.

## Kiểm tra

- `python3 -m unittest discover -s files/tests -p 'test_timeline_upgrade.py'`
- `node files/tests/test_timeline_frontend.cjs`
- Các bộ automation_pipeline, automation_lock, scene_sourcer, video_planner,
  media_match, source_dedupe và render_publish_gate.

Kiểm thử UI bằng project tạm trong repo. Không dùng project thật để thử sửa,
thay source hoặc mô phỏng tiến trình.
