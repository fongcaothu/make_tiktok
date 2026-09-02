// logo_ocr.swift — OCR mot tam anh bang Vision cua macOS, in ra JSON.
//
// Dung chung voi files/logo_check.py: dich mot lan bang swiftc roi goi lai
// (giong cutout.swift). Khong tai model, khong can mang.
//
//   swiftc -O files/logo_ocr.swift -o <cache>/logo_ocr
//   logo_ocr <anh>   -> JSON array: [{"text","conf","x","y","w","h"}, ...]
//
// Toa do chuan hoa 0..1, goc duoi-trai (he toa do cua Vision). Ma thoat:
// 0 xong (co the rong) · 2 loi (khong doc duoc anh).

import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count >= 2 else {
    FileHandle.standardError.write("logo_ocr: dung: logo_ocr <anh>\n".data(using: .utf8)!)
    exit(2)
}

let path = args[1]
guard let img = NSImage(contentsOfFile: path),
      let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    FileHandle.standardError.write("logo_ocr: khong doc duoc anh: \(path)\n".data(using: .utf8)!)
    exit(2)
}

let req = VNRecognizeTextRequest { r, _ in
    guard let results = r.results as? [VNRecognizedTextObservation] else { return }
    var out: [[String: Any]] = []
    for o in results {
        guard let t = o.topCandidates(1).first else { continue }
        let b = o.boundingBox
        out.append([
            "text": t.string,
            "conf": t.confidence,
            "x": b.origin.x,
            "y": b.origin.y,
            "w": b.size.width,
            "h": b.size.height,
        ])
    }
    if let data = try? JSONSerialization.data(withJSONObject: out),
       let s = String(data: data, encoding: .utf8) {
        print(s)
    }
}
req.recognitionLevel = .accurate
req.recognitionLanguages = ["vi-VN", "en-US"]
req.usesLanguageCorrection = true

let handler = VNImageRequestHandler(cgImage: cg)
try? handler.perform([req])
