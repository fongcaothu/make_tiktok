// Chay tren chinh trang web UI. Lam DUNG hai viec:
//
//   1. Cam mot cai moc len DOM de trang biet extension DANG co mat.
//   2. Ping server, de /api/init khong noi sai.
//
// Viec 1 moi la thu quan trong. Truoc day trang hoi server ("da bao gio thay
// extension chua?"), ma server giu cau tra loi trong MOT BIEN NHO — con
// extension thi chi ping luc duoc cai dat va luc Chrome khoi dong. Server
// (LaunchAgent, KeepAlive) khoi dong lai thuong xuyen hon Chrome rat nhieu,
// nen sau moi lan do nut Google bi khoa cho toi khi nguoi dung khoi dong lai
// Chrome. Cai moc nay thi noi tinh trang NGAY LUC NAY, khong nho gi ca.
document.documentElement.dataset.mtkExt =
  (chrome.runtime.getManifest && chrome.runtime.getManifest().version) || '1';
fetch('/api/ext-ping', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: '{}'
}).catch(() => {});
