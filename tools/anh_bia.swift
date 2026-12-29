// Ảnh bìa video, chạy bằng khung có sẵn của macOS (Vision, Core Image, Core Text), không cần cài thêm, không gọi mạng.
//   anh_bia analyze a.jpg b.jpg ...   mỗi ảnh một dòng JSON: khuôn mặt, chữ in sẵn, điểm đẹp, vùng nổi bật (toạ độ 0..1, gốc trên trái)
//   anh_bia render spec.json          ghép khung hình + chữ thành ảnh bìa JPEG
// core/thumbs.py tự biên dịch file này ở lần dùng đầu (cần Xcode Command Line Tools).
import AppKit
import CoreImage
import CoreText
import Foundation
import Vision

func fail(_ msg: String) -> Never {
    FileHandle.standardError.write((msg + "\n").data(using: .utf8)!)
    exit(1)
}

func loadImage(_ path: String) -> CGImage? {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(src, 0, nil)
}

// Vision tính gốc dưới trái, đổi về gốc trên trái
func box(_ r: CGRect) -> [Double] { [Double(r.minX), Double(1 - r.maxY), Double(r.width), Double(r.height)] }

func analyze(_ path: String) -> [String: Any] {
    var out: [String: Any] = ["f": path, "faces": [], "pets": [], "text": [], "score": 0.0, "sal": [], "tags": [String: Double]()]
    guard let cg = loadImage(path) else { return out }
    let handler = VNImageRequestHandler(cgImage: cg)
    let face = VNDetectFaceCaptureQualityRequest()
    let text = VNRecognizeTextRequest()
    text.recognitionLevel = .accurate   // chế độ nhanh không thấy chữ Trung, Nhật
    text.recognitionLanguages = ["zh-Hans", "ja-JP", "vi-VT", "en-US"]
    text.usesLanguageCorrection = false
    text.minimumTextHeight = 0.015      // mặc định 1/32 chiều cao, bỏ sót phụ đề nhỏ của video ngang
    let sal = VNGenerateAttentionBasedSaliencyImageRequest()
    let pets = VNRecognizeAnimalsRequest()      // chó, mèo: có khung vị trí
    let kinds = VNClassifyImageRequest()        // con vật khác, món ăn: chỉ biết có hay không
    var reqs: [VNRequest] = [face, text, sal, pets, kinds]
    var beauty: VNImageBasedRequest?
    if #available(macOS 15.0, *) {
        let b = VNCalculateImageAestheticsScoresRequest()
        beauty = b
        reqs.append(b)
    }
    for r in reqs { try? handler.perform([r]) }   // từng yêu cầu một: cái nào máy không hỗ trợ thì chỉ thiếu cái đó
    out["faces"] = (face.results ?? []).map { box($0.boundingBox) + [Double($0.faceCaptureQuality ?? 0)] }
    out["text"] = (text.results ?? []).filter { $0.confidence > 0.25 }.map { box($0.boundingBox) }
    out["pets"] = (pets.results ?? []).filter { $0.confidence > 0.6 }.map { box($0.boundingBox) }
    for k in kinds.results ?? [] where ["animal", "food"].contains(k.identifier) {
        var tags = out["tags"] as! [String: Double]
        tags[k.identifier] = Double(k.confidence)
        out["tags"] = tags
    }
    if let s = sal.results?.first?.salientObjects?.first { out["sal"] = box(s.boundingBox) }
    if #available(macOS 15.0, *), let b = beauty as? VNCalculateImageAestheticsScoresRequest, let o = b.results?.first {
        out["score"] = Double(o.overallScore)
    }
    return out
}

// ---------- Ghép ảnh bìa ----------
struct Line: Decodable { let t: String; let hl: Bool }
struct Spec: Decodable {
    let img: String, out: String, w: Int, h: Int
    let lines: [Line]
    let zone: String      // top | bottom
    let style: String     // vang | do | trang
    let crop: [Double]    // vùng lấy trong khung hình, 0..1, gốc trên trái
    let hide: [[Double]]  // phụ đề in sẵn nằm dưới dải chữ: làm nhoè đúng các ô này (0..1 của ảnh bìa, gốc trên trái)
}

func color(_ hex: UInt32) -> CGColor {
    CGColor(srgbRed: CGFloat((hex >> 16) & 255) / 255, green: CGFloat((hex >> 8) & 255) / 255, blue: CGFloat(hex & 255) / 255, alpha: 1)
}

func ctLine(_ s: String, _ size: CGFloat, _ fill: CGColor) -> CTLine {
    let font = NSFont(name: "HelveticaNeue-CondensedBlack", size: size) ?? NSFont.systemFont(ofSize: size, weight: .black)
    return CTLineCreateWithAttributedString(NSAttributedString(string: s, attributes: [
        .font: font, NSAttributedString.Key(kCTForegroundColorAttributeName as String): fill,
    ]))
}
func inkBox(_ l: CTLine) -> CGRect { CTLineGetBoundsWithOptions(l, .useGlyphPathBounds) }   // khung sát nét chữ, tính cả dấu tiếng Việt

func render(_ sp: Spec) {
    guard let cg = loadImage(sp.img) else { fail("Không đọc được khung hình.") }
    let W = CGFloat(sp.w), H = CGFloat(sp.h), full = CGRect(x: 0, y: 0, width: W, height: H)
    let iw = CGFloat(cg.width), ih = CGFloat(cg.height), c = sp.crop.map { CGFloat($0) }
    guard c.count == 4, c[2] > 0.05, c[3] > 0.05, let part = cg.cropping(to: CGRect(x: c[0] * iw, y: c[1] * ih, width: c[2] * iw, height: c[3] * ih).integral)
    else { fail("Vùng cắt không hợp lệ.") }
    let ci = CIContext()

    // Phủ kín khung, phần thừa cắt đều hai bên
    let k = max(W / CGFloat(part.width), H / CGFloat(part.height))
    var base = CIImage(cgImage: part).applyingFilter("CILanczosScaleTransform", parameters: ["inputScale": k, "inputAspectRatio": 1.0])
    base = base.transformed(by: CGAffineTransform(translationX: (W - base.extent.width) / 2 - base.extent.minX, y: (H - base.extent.height) / 2 - base.extent.minY)).cropped(to: full)
    base = base.applyingFilter("CIVibrance", parameters: ["inputAmount": 0.28])
        .applyingFilter("CIColorControls", parameters: ["inputContrast": 1.06, "inputSaturation": 1.04])
        .applyingFilter("CIUnsharpMask", parameters: ["inputRadius": 2.2, "inputIntensity": 0.45]).cropped(to: full)

    // Phụ đề in sẵn: nhoè đúng chỗ đó, viền mềm, phần còn lại (quần áo, con vật) vẫn rõ
    let top = sp.zone == "top", has = !sp.lines.isEmpty
    if !sp.hide.isEmpty {
        let blur = base.clampedToExtent().applyingFilter("CIGaussianBlur", parameters: ["inputRadius": W * 0.045]).cropped(to: full)
        var mask = CIImage(color: .black).cropped(to: full)
        for h in sp.hide.map({ $0.map { CGFloat($0) } }) where h.count == 4 {
            let px = W * 0.03, py = h[3] * H * 0.35 + W * 0.012
            let r = CGRect(x: h[0] * W, y: (1 - h[1] - h[3]) * H, width: h[2] * W, height: h[3] * H).insetBy(dx: -px, dy: -py)
            mask = CIImage(color: .white).cropped(to: r).composited(over: mask)
        }
        mask = mask.clampedToExtent().applyingFilter("CIGaussianBlur", parameters: ["inputRadius": W * 0.012]).cropped(to: full)
        base = blur.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": base, "inputMaskImage": mask]).cropped(to: full)
    }
    guard let bg = ci.createCGImage(base, from: full),
          let ctx = CGContext(data: nil, width: sp.w, height: sp.h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                              bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { fail("Không tạo được ảnh.") }
    ctx.draw(bg, in: full)

    if has {
        let dark = CGGradient(colorsSpace: nil, colors: [CGColor(gray: 0, alpha: 0), CGColor(gray: 0, alpha: 0.42), CGColor(gray: 0, alpha: 0.72)] as CFArray, locations: [0, 0.4, 1])!
        ctx.drawLinearGradient(dark, start: CGPoint(x: 0, y: top ? H * 0.5 : H * 0.55), end: CGPoint(x: 0, y: top ? H : 0), options: [])

        let land = W > H, maxW = W * (land ? 0.86 : 0.9), maxH = H * (land ? 0.42 : 0.27), cap = land ? H * 0.21 : W * 0.2
        // Mỗi dòng tự phóng cho đầy bề ngang, dòng to nhất không quá 1,45 lần dòng nhỏ nhất
        var sizes = sp.lines.map { min(cap, maxW / max(inkBox(ctLine($0.t, 100, .white)).width, 1) * 100) }
        let least = sizes.min()!
        sizes = sizes.map { min($0, least * 1.45) }
        func gap(_ i: Int) -> CGFloat { min(sizes[i], sizes[i - 1]) * (sp.style == "do" && (sp.lines[i].hl || sp.lines[i - 1].hl) ? 0.36 : 0.22) }
        func total() -> CGFloat {
            zip(sp.lines, sizes).map { inkBox(ctLine($0.t, $1, .white)).height }.reduce(0, +) + sizes.indices.dropFirst().map(gap).reduce(0, +)
        }
        let t = total()
        if t > maxH { sizes = sizes.map { $0 * maxH / t } }

        var y = top ? H * (land ? 0.93 : 0.835) : H * (land ? 0.09 : 0.17) + total()   // mép trên của dòng đầu
        for (i, ln) in sp.lines.enumerated() {
            if i > 0 { y -= gap(i) }
            let hl = ln.hl && sp.style != "trang", inBox = hl && sp.style == "do"
            let fill = hl && !inBox ? color(0xFFE21A) : color(0xFFFFFF)
            let line = ctLine(ln.t, sizes[i], fill), r = inkBox(line)
            let x = (land ? W * 0.05 : (W - r.width) / 2) - r.minX, by = y - r.maxY
            if inBox {
                let p = sizes[i] * 0.15
                ctx.setFillColor(color(0xE3170A))
                ctx.addPath(CGPath(roundedRect: CGRect(x: x + r.minX - p * 1.3, y: y - r.height - p, width: r.width + p * 2.6, height: r.height + p * 2), cornerWidth: p, cornerHeight: p, transform: nil))
                ctx.fillPath()
            } else {
                ctx.saveGState()
                ctx.setShadow(offset: CGSize(width: 0, height: -sizes[i] * 0.05), blur: sizes[i] * 0.12, color: CGColor(gray: 0, alpha: 0.75))
                ctx.setTextDrawingMode(.stroke)
                ctx.setLineWidth(sizes[i] * 0.15)
                ctx.setLineJoin(.round)
                ctx.setStrokeColor(color(0x0B0B0B))
                ctx.textPosition = CGPoint(x: x, y: by)
                CTLineDraw(line, ctx)
                ctx.restoreGState()
            }
            ctx.setTextDrawingMode(.fill)
            ctx.textPosition = CGPoint(x: x, y: by)
            CTLineDraw(line, ctx)
            y -= r.height
        }
    }
    guard let img = ctx.makeImage(), let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: sp.out) as CFURL, "public.jpeg" as CFString, 1, nil) else { fail("Không ghi được ảnh.") }
    CGImageDestinationAddImage(dst, img, [kCGImageDestinationLossyCompressionQuality: 0.88] as CFDictionary)
    if !CGImageDestinationFinalize(dst) { fail("Không ghi được ảnh.") }
}

let args = Array(CommandLine.arguments.dropFirst())
switch args.first {
case "analyze":
    for p in args.dropFirst() {
        autoreleasepool {
            let d = try! JSONSerialization.data(withJSONObject: analyze(p))
            print(String(data: d, encoding: .utf8)!)
        }
    }
case "render" where args.count > 1:
    guard let d = FileManager.default.contents(atPath: args[1]), let sp = try? JSONDecoder().decode(Spec.self, from: d) else { fail("Không đọc được yêu cầu.") }
    render(sp)
default:
    fail("Dùng: anh_bia analyze ẢNH... | render SPEC.json")
}
