import Foundation
import Vision
import AppKit

// QA Shift system OCR helper (macOS Vision framework, built in; no download).
// Compiled once by qa_shift/multimodal.py into data/cache/. Usage: qa_shift_ocr <image> [fast|accurate] [en-US,de-DE]
// Prints a JSON list of {text, confidence, box}; box is x, y, width, height in 0-1 with origin bottom-left.
let args = CommandLine.arguments
guard args.count >= 2, let image = NSImage(contentsOfFile: args[1]),
      let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    FileHandle.standardError.write("cannot read image\n".data(using: .utf8)!)
    exit(2)
}
let request = VNRecognizeTextRequest()
request.recognitionLevel = (args.count > 2 && args[2] == "fast") ? .fast : .accurate
request.usesLanguageCorrection = true
if args.count > 3 { request.recognitionLanguages = args[3].split(separator: ",").map(String.init) }
let handler = VNImageRequestHandler(cgImage: cg, options: [:])
do { try handler.perform([request]) } catch {
    FileHandle.standardError.write("\(error)\n".data(using: .utf8)!)
    exit(3)
}
var out: [[String: Any]] = []
for obs in request.results ?? [] {
    guard let top = obs.topCandidates(1).first else { continue }
    let b = obs.boundingBox
    out.append(["text": top.string, "confidence": top.confidence,
                "box": [b.origin.x, b.origin.y, b.size.width, b.size.height]])
}
let data = try! JSONSerialization.data(withJSONObject: out, options: [])
print(String(data: data, encoding: .utf8)!)
