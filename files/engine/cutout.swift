// Tach nen mot tam anh bang Vision cua macOS — dung bo mo hinh chay ngay tren
// may, DUNG cai ma Preview goi la "Remove Background". Khong tai model, khong
// can mang, khong them mot goi pip nao.
//
// Vi sao la Swift chu khong phai Python: server chay bang Python he thong (chi
// thu vien chuan) va venv cua VieNeu thi khong co pyobjc — khong duong nao goi
// toi framework Vision tu Python ca. `swiftc` co san trong Command Line Tools,
// ma webui.py da quen loi goi mot chuong trinh ngoai qua subprocess roi (Pillow,
// VieNeu, ffmpeg).
//
//   swiftc -O files/cutout.swift -o <cache>/cutout
//   cutout <anh vao> <anh ra .png>
//
// Ma thoat:  0 xong · 2 loi · 3 khong tim thay chu the nao trong anh
// (webui.py doc ma 3 de noi dung cau — "anh nay khong co chu the ro rang" khac
// han "may khong chay duoc bo tach nen").

import Foundation
import Vision
import CoreImage

func die(_ s: String, _ code: Int32 = 2) -> Never {
    FileHandle.standardError.write(("cutout: " + s + "\n").data(using: .utf8)!)
    exit(code)
}

let args = CommandLine.arguments
guard args.count >= 3 else { die("dung: cutout <anh vao> <anh ra.png>") }
let src = URL(fileURLWithPath: args[1])
let dst = URL(fileURLWithPath: args[2])

// applyOrientationProperty: anh chup bang dien thoai xoay bang co EXIF, khong
// bat co nay thi tam PNG ra nam ngang trong khi tren ban dung no dung — hai
// ben lech nhau ma nhin ma nguon thi khong thay gi sai.
guard let ci = CIImage(contentsOf: src,
                       options: [.applyOrientationProperty: true])
        ?? CIImage(contentsOf: src) else { die("khong doc duoc anh") }

let req = VNGenerateForegroundInstanceMaskRequest()
let handler = VNImageRequestHandler(ciImage: ci, options: [:])
do { try handler.perform([req]) } catch { die("Vision loi: \(error.localizedDescription)") }

guard let obs = req.results?.first, !obs.allInstances.isEmpty else {
    die("khong tim thay chu the nao", 3)
}

// allInstances: giu MOI chu the tim duoc, khong phai chi cai to nhat. Anh tin
// tuc thuong co hai ba nguoi trong khung, bo bot la nguoi dung tuong bo tach
// nen lam hong anh.
let masked: CVPixelBuffer
do {
    masked = try obs.generateMaskedImage(ofInstances: obs.allInstances,
                                         from: handler,
                                         croppedToInstancesExtent: false)
} catch { die("tach nen loi: \(error.localizedDescription)") }

guard let cs = CGColorSpace(name: CGColorSpace.sRGB) else { die("khong co sRGB") }
do {
    try CIContext().writePNGRepresentation(of: CIImage(cvPixelBuffer: masked),
                                           to: dst, format: .RGBA8, colorSpace: cs)
} catch { die("ghi PNG loi: \(error.localizedDescription)") }

print("ok \(Int(ci.extent.width))x\(Int(ci.extent.height)) instances=\(obs.allInstances.count)")
