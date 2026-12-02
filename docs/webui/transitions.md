# Chuyển cảnh

> **Tab Chuyển cảnh đang ẩn.** Bật lại: `const TRTAB = true` trong `static/app.js` — không gỡ gì khác.
> Trong lúc ẩn, engine vẫn render khoá `tr` của plan, preview vẫn vẽ, thẻ chuyển
> cảnh vẫn hiện trên timeline (bấm vào thì báo tab đang ẩn). `deckTab()` không
> mở pane ẩn, `trPick()` trả về ngay, hàng tiêu đề là `.ptabs.onetab`.

Tab thứ hai của bảng Thuộc tính: thư viện transition của `xfade`.

| thao tác | việc |
|---|---|
| kéo ô thả xuống track Cảnh chính | đặt vào ranh giới gần con trỏ nhất (`trNearest()`) |
| rê chuột vào ô | ảnh động trong thẻ nổi `#txhov` |
| bấm vạch giữa hai cảnh | chọn ranh giới, tab tự mở |
| bấm ô khi đã chọn vạch | đặt vào vạch đó |
| ô Thời lượng · 🗑 | đổi độ dài · bỏ |

## Dữ liệu: `tr` neo vào cảnh BÊN PHẢI

```json
{"src": "02.png", "dur": 4, "tr": {"fx": "slideleft", "dur": 0.5}}
```

`tr` = chuyển cảnh đi **vào** cảnh này — kéo, cắt, xoá cảnh không làm nó trôi.
Phải bỏ `tr` ở: `dupScene()`, nửa phải của `cutOne()`, `pasteClips()`, và
`NOT_PROP`.

`trFix()` nằm trong `drawSrcTrack()` (track còn vẽ từ `redrawTracks`, `drawAll`):

- cảnh đầu không có `tr`;
- `fx` không có trong `xfade_names()` thì bỏ — **chỉ khi `TRC` đã nạp**;
- `dur` kẹp trong `[0,08 · 0,9×min(trái, phải)]`, hết chỗ thì bỏ;
- `TRSEL` ra ngoài mảng thì thả.

Engine kẹp lần nữa trong `scene_joins()`.

## Engine

**Tổng độ dài không đổi vì có chuyển cảnh.** Cảnh trái dựng dài thêm `td`, phần
chồng ăn vào đó:

```
build_clip(src, d + pads[i], …)     pads[i] = td cua ranh gioi NGAY SAU canh i
xfade offset = acc - td             acc = do dai da ghep duoc
```

Cửa sổ chuyển cảnh là `[T, T+td]` (ngay sau giây ranh giới).

- Cảnh video phải còn dư vật liệu (`duration_of − 0,05 − in − dur`), không đủ
  `TD_MIN` thì bỏ chuyển cảnh và cảnh báo (không để `-stream_loop` nhảy về đầu).
- `stitch()` gom các clip liền nhau không có chuyển cảnh thành đoạn, concat copy,
  rồi mới xfade các đoạn. Không có chuyển cảnh nào → đúng một `concat()` như cũ.
- Cờ CLI `--transition fade|whip` áp cho mọi ranh giới khi không cảnh nào có `tr`.
- Danh sách đọc thẳng từ ffmpeg: `xfade_names()` bóc `ffmpeg -h filter=xfade`
  (bỏ `custom`). `TRANS_LBL` chỉ thêm nhãn Việt + nhóm; kiểu chưa có nhãn rơi
  vào "Khác".

## Preview trên khung chính

- Hai tầng `#pvdeckA` / `#pvdeckB`, cùng đi qua **một** `paintDeck(D, i, u,
  bgOn, editable)` (giữ phép toán khớp `zoompan`). Ở lại `paintStage()`: `.now`
  trên timeline, `applyLevels()`, `paintOvEdit()`.
- `u` của tầng A chia cho `dur + td`. Tầng B `muted`.
- `trFocus()` đẩy thanh trắng vào giữa cửa sổ, gọi `setTime()` **rồi**
  `tickPlayhead()`.

| nhóm | cách vẽ |
|---|---|
| `slide*` `cover*` `reveal*` (12) | `transform: translate` hai tầng (`TX_MOVE`) |
| còn lại (46) | mặt nạ alpha trên tầng B |

**Mặt nạ sinh từ chính ffmpeg**: `/api/xfade-mask` chạy `xfade` giữa khung đen và
khung trắng, xếp `MASK_N` = 24 khung thành sprite, đặt bằng `mask-image`. Không
có công thức CSS nào để chép sai.

- `extractplanes=r` đòi `gbrp`; **không** qua `format=gray` (dải 16..235).
- `TRMASK_N` (JS) = `MASK_N` (Python).
- `mask-size`/`mask-position` tính theo `PVW`/`PVH` (`offsetWidth`, chưa nhân
  zoom).

## Thư viện và ảnh động

- Mỗi ô là thẻ chữ 30px; ảnh động chỉ trong một thẻ nổi `#txhov`
  (`position:fixed`) — 58 sprite chạy cùng lúc làm giật máy.
- Ảnh động là **sprite** 14 khung (`xfade_strip()`), CSS `steps()`; không dùng
  GIF (trình duyệt có thể chặn tự chạy).

```css
@keyframes txsprite{ to{ background-position-x: calc(var(--w) * var(--n) * -1) } }
.txsp{ --n:14; background-size: calc(var(--w) * var(--n)) 100%;
       animation: txsprite var(--sp) steps(var(--n)) infinite }
```

- `--n` = `PREV_N`; `fps` = `PREV_N / tổng_thời_lượng`.
- `warm_xfade()` sinh sẵn lúc khởi động (cache `~/Library/Caches/make_tiktok/xfade/`),
  ghi file tạm rồi `replace()`.
- Khung mẫu: `gradients` phải khai rõ `x0/y0/x1/y1`; lưới trắng `drawgrid` để
  thấy kiểu không đổi bố cục.
- Chạy lại từ khung 0: `animation:'none'` → đọc `offsetWidth` → `''`.
  `drawTransPane()` gọi `trHover(null)` đầu tiên. Điện thoại bỏ qua hover.
- Chiều cao: flex suốt `panel → pane → list` với `min-height:0` (chỉ
  `max-height` thì không ra thanh cuộn). Điện thoại:
  `body.txtab .deck{grid-template-rows:36% 1fr auto}`.

## Giao diện

- Cả track là vùng thả; lúc kéo vạch nở 34px (`body.txdrag`), `#dragtag` báo
  "cảnh 2 → 3".
- `.txb` `z-index` > 6.
- Ô Thời lượng nằm trong `<div class="insp compact">`.
- Điện thoại: chọn vạch trước, bấm ô sau; `body.txtab` cho mọi vạch Cảnh chính
  bấm được, rộng 30px.
