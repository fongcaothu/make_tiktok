# Phân tích video đối thủ — khuôn chung

> Dùng cho **bất kỳ video nào của bất kỳ kênh nào**. Không gắn với một kênh cụ thể.
>
> Việc này khác với `.agents/skills/competitor-video/SKILL.md`: file đó nói **hệ
> thống tái biên tập** một video đối thủ thành clip của mình (tải → nghe → TTS →
> cắt lại footage). Còn đây là **cách nghiên cứu để học**, kết quả là một bản
> phân tích cho người đọc, không phải một project render.

Ví dụ đã điền đầy đủ: [`examples/kosocho-2026-08-31.md`](examples/kosocho-2026-08-31.md).

---

## Thu dữ liệu trước, nhận định sau

Chạy đúng thứ tự này rồi mới viết nhận xét — viết trước rồi đi tìm số để chống
lưng là cách nhanh nhất để tự lừa mình:

```bash
yt-dlp <link>                       # bản KHÔNG watermark, xem docs/automation/sources-editing.md
ffprobe <file>                      # độ dài, độ phân giải, codec, fps, có tiếng không
python3 files/ingest/video_understand.py   # tách audio · silencedetect · keyframe · dò cắt cảnh
```

Rồi cho model **nghe** audio và **xem** keyframe. Ghi lại chính xác đã xem
keyframe ở những giây nào — người đọc sau phải kiểm lại được.

---

## Chín mục bắt buộc

| # | Mục | Phải có gì |
|---|---|---|
| 1 | **Thông tin cơ bản & hiệu năng** | độ dài, định dạng/fps/codec, ngày đăng, view · like · comment · share. Ghi cả **tỷ lệ** (like/view), không chỉ số tuyệt đối |
| 2 | **Chủ đề & thông điệp** | video nói về cái gì, nhắm vào cảm xúc nào, hashtag/mùa vụ đi kèm |
| 3 | **Lời đọc nguyên văn** | transcript **đúng từng chữ**, kèm số ký tự. Không tóm tắt — nhịp câu là dữ liệu |
| 4 | **Cấu trúc & nhịp** | bảng theo khoảng thời gian: mỗi đoạn từ giây nào đến giây nào, nội dung gì. Kèm **số điểm cắt** và nhận xét cắt nhanh hay chậm |
| 5 | **Chữ trên màn hình** | nguyên văn, kèm giây xuất hiện. Đây thường là hook thật sự của clip |
| 6 | **Âm thanh** | có voice người thật hay TTS, có nhạc nền không, tiếng hiện trường giữ hay bỏ |
| 7 | **Điểm mạnh — vì sao viral** | mỗi ý phải neo vào một quan sát ở mục 1–6, không phải cảm giác chung chung |
| 8 | **Điểm yếu / cơ hội** | chỗ họ làm sơ sài mà mình làm tốt hơn được |
| 9 | **Bài học áp dụng** | bảng hai cột: *bài học* → *áp dụng thế nào vào make_tiktok*. Phải cụ thể tới mức làm được ngay |

Cuối bài thêm **Phụ lục — dữ liệu kỹ thuật đã thu**: đường dẫn file gốc, các
bước đã chạy, danh sách keyframe đã xem.

---

## Bốn luật giữ cho bản phân tích còn dùng được

1. **Số đo phải là số đo thật.** Mọi con số trong mục 1 và 4 lấy từ `ffprobe` /
   trang video, không ước lượng bằng mắt.

2. **Nói rõ chỗ đang SUY LUẬN.** Vision model trả `enough_context = false` thì
   phải ghi ra. Bản ví dụ có đúng một dòng như vậy ở phụ lục — mối liên hệ giữa
   hai đoạn footage là suy ra từ lời đọc, không phải nhìn thấy. Bỏ dòng đó đi
   thì cả bài đọc như thể mọi thứ đều chắc chắn.

3. **Không chép nguyên si.** Mục 9 là *bài học*, không phải công thức để nhân
   bản clip của người ta. Lấy cấu trúc và nhịp, không lấy nội dung.

4. **Một file cho một video, đặt tên theo `<kênh>-<ngày>.md`** trong
   `examples/`. Đừng gộp nhiều video vào một file: mỗi bài phân tích có bộ số
   riêng, gộp lại là không đối chiếu được với cái gì nữa.
