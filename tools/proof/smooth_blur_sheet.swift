// tools/proof/smooth_blur_sheet.swift — lays PNG panels and plain-word labels into one PNG, for
// `smooth_blur_proof.py --sheets` (spec §11 WF-7). Built alone by `swift_build.build`; it knows
// nothing of Frame Job.
//
//   smooth_blur_sheet SPEC.json
//
// SPEC: {"out": PATH, "title": TEXT, "note": TEXT, "columns": N, "panels": [{"png": PATH,
// "crop": [x, y, width, height] (the PNG's pixels from its top left; absent = all of it),
// "scale": 2, "label": TEXT}]}. Panels run left to right in `columns`, each row as tall as its
// tallest. A panel drawn at a scale of 1 or more keeps its pixels square (nearest), a smaller one is
// smoothed. Exit 2 with a sentence on stderr for anything it cannot read or write.
import AppKit

struct Panel: Decodable {
    let png: String
    let crop: [Double]?
    let scale: Double
    let label: String
}

struct Sheet: Decodable {
    let out: String
    let title: String
    let note: String
    let columns: Int
    let panels: [Panel]
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data("smooth_blur_sheet: \(message)\n".utf8))
    exit(2)
}

guard CommandLine.arguments.count == 2,
    let data = FileManager.default.contents(atPath: CommandLine.arguments[1]),
    let sheet = try? JSONDecoder().decode(Sheet.self, from: data), sheet.columns > 0
else { fail("usage: smooth_blur_sheet SPEC.json") }

let margin: CGFloat = 24
let labelHeight: CGFloat = 40
let headHeight: CGFloat = sheet.title.isEmpty ? 0 : 92

func text(_ string: String, size: CGFloat, weight: NSFont.Weight) -> NSAttributedString {
    NSAttributedString(
        string: string,
        attributes: [
            .font: NSFont.systemFont(ofSize: size, weight: weight), .foregroundColor: NSColor.white,
        ])
}

let images: [(CGImage, CGSize)] = sheet.panels.map { panel in
    guard let source = CGImageSourceCreateWithURL(
        URL(fileURLWithPath: panel.png) as CFURL, nil),
        let whole = CGImageSourceCreateImageAtIndex(source, 0, nil)
    else { fail("cannot read \(panel.png)") }
    var image = whole
    if let crop = panel.crop {
        guard crop.count == 4,
            let cut = whole.cropping(
                to: CGRect(x: crop[0], y: crop[1], width: crop[2], height: crop[3]))
        else { fail("cannot crop \(panel.png) to \(crop)") }
        image = cut
    }
    return (
        image,
        CGSize(
            width: (CGFloat(image.width) * panel.scale).rounded(),
            height: (CGFloat(image.height) * panel.scale).rounded())
    )
}

// Each column as wide as its widest panel, each row as tall as its tallest.
var widths = [CGFloat](repeating: 0, count: sheet.columns)
var heights: [CGFloat] = []
for (index, (_, size)) in images.enumerated() {
    let column = index % sheet.columns
    if column == 0 { heights.append(0) }
    widths[column] = max(widths[column], size.width)
    heights[heights.count - 1] = max(heights[heights.count - 1], size.height)
}
let title = text(sheet.title, size: 30, weight: .semibold)
let note = text(sheet.note, size: 18, weight: .regular)
let width = max(
    widths.reduce(0, +) + margin * CGFloat(sheet.columns + 1),
    max(title.size().width, note.size().width).rounded(.up) + 2 * margin)
let height = heights.reduce(0) { $0 + $1 + labelHeight + margin } + headHeight + margin

guard let context = CGContext(
    data: nil, width: Int(width), height: Int(height), bitsPerComponent: 8, bytesPerRow: 0,
    space: CGColorSpace(name: CGColorSpace.sRGB)!,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
else { fail("no context of \(Int(width)) × \(Int(height))") }
context.setFillColor(CGColor(srgbRed: 0.13, green: 0.13, blue: 0.13, alpha: 1))
context.fill(CGRect(x: 0, y: 0, width: width, height: height))
NSGraphicsContext.current = NSGraphicsContext(cgContext: context, flipped: false)
if headHeight > 0 {
    title.draw(at: CGPoint(x: margin, y: height - margin - 36))
    note.draw(at: CGPoint(x: margin, y: height - margin - 68))
}
var top = headHeight + margin
for (index, (image, size)) in images.enumerated() {
    let column = index % sheet.columns
    let x = margin + widths[0..<column].reduce(0) { $0 + $1 + margin }
    text(sheet.panels[index].label, size: 20, weight: .medium)
        .draw(at: CGPoint(x: x, y: height - top - labelHeight + 10))
    context.interpolationQuality = sheet.panels[index].scale >= 1 ? .none : .high
    context.draw(
        image,
        in: CGRect(
            x: x, y: height - top - labelHeight - size.height, width: size.width,
            height: size.height))
    if column == sheet.columns - 1 {
        top += heights[index / sheet.columns] + labelHeight + margin
    }
}
guard let made = context.makeImage(),
    let png = NSBitmapImageRep(cgImage: made).representation(using: .png, properties: [:]),
    (try? png.write(to: URL(fileURLWithPath: sheet.out))) != nil
else { fail("cannot write \(sheet.out)") }
print("\(Int(width)) × \(Int(height))")
