// Reconoce texto en una imagen con Vision (todo en el equipo).
// Salida: una línea por palabra «x0 y0 x1 y1<TAB>texto», en fracciones desde arriba.
import Foundation
import Vision

let url = URL(fileURLWithPath: CommandLine.arguments[1])
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.recognitionLanguages = ["es-ES", "en-US"]
request.usesLanguageCorrection = false
request.minimumTextHeight = 0.004  // sin esto omite la letra pequeña
try VNImageRequestHandler(url: url).perform([request])
for observation in request.results ?? [] {
    guard let best = observation.topCandidates(1).first else { continue }
    let line = best.string
    var start = line.startIndex
    for part in line.split(separator: " ") {
        let range = line.range(of: part, range: start..<line.endIndex)!
        start = range.upperBound
        guard let box = try? best.boundingBox(for: range)?.boundingBox else { continue }
        print(box.minX, 1 - box.maxY, box.maxX, 1 - box.minY, separator: " ", terminator: "")
        print("\t\(part)")
    }
}
