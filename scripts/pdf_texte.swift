// Extrait le texte d'un PDF, une page par bloc séparé par un saut de page (\f).
// Utilisé par verifier.py (PDFKit, fourni avec macOS).
import PDFKit

let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
var pages: [String] = []
for i in 0..<doc.pageCount {
    pages.append(doc.page(at: i)?.string ?? "")
}
print(pages.joined(separator: "\u{0C}"))
