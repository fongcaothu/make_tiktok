# Remotion engine (optional)

Folder này chỉ chứa engine Remotion và giao diện dòng lệnh để layer Remotion
trong V1 gọi khi cần motion graphic phức tạp. Không có WebUI, backend, project
store hay Remotion Studio riêng. V1/ffmpeg vẫn là engine mặc định của
Automakevideo; Node chỉ được gọi sau khi người dùng khởi tạo layer Remotion cho
project.

## Cài và kiểm tra

```bash
cd /Users/mac/Desktop/automakevideo/remotion-v2
export PATH="/opt/homebrew/opt/node@22/bin:$PATH"
npm install
npm run check
```

## Render một manifest

```bash
npm run render -- \
  --manifest /Users/mac/Desktop/automakevideo/remotion-v2/examples/manifest.example.json \
  --out /tmp/remotion-example.mp4
```

Manifest dùng đơn vị frame và có bốn layer: `image`, `video`, `audio`, `text`.
Đường dẫn media có thể tuyệt đối hoặc tương đối với file manifest. Engine sao
chép media vào vùng runtime riêng trong lúc render rồi tự dọn; không sửa file
nguồn. Các motion có sẵn: `none`, `fade`, `slide-up`, `slide-left`, `zoom-in`,
`zoom-out`.

V1 gọi cùng hợp đồng này qua `legacy/files/remotion_bridge.py`. WebUI lưu nguyên
container manifest và mọi thuộc tính clip trong `_plan.json`; lúc xuất video,
container được render thành WebM trong suốt rồi ghép trên B-roll, dưới layer
Chữ/Hook. Project chưa khởi tạo hoặc đang tắt mắt layer Remotion không gọi Node.
