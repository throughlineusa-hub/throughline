import AppKit
import PDFKit

// PDFKit can read a two-column layout in a different order from Markdown.
// Compare word and number counts, omitting running headers and markup.
private func words(_ text: String) -> [String: Int] {
    let tokens = captures(#"(\$?[\p{L}\p{N}_]+(?:[.,]\d+)*%?)"#, in: text.lowercased())
    return tokens.reduce(into: [:]) { $0[$1[0], default: 0] += 1 }
}

private func printedBlock(_ block: String) -> String {
    guard block.hasPrefix("```mermaid") else { return linkLabels(block) }
    if block.contains("erDiagram") {
        let nodes = Set(captures(#"\b([A-Z]+)\b"#, in: block).map { $0[0] })
        let labels = captures(#": (\w+)"#, in: block).map { $0[0] }
        return (Array(nodes) + labels).joined(separator: " ")
    }
    let nodes = captures(#"\[([^\]]+)\]"#, in: block)
    let labels = captures(#"\|([a-zA-Z ]+)\|"#, in: block)
    return (nodes + labels).map { $0[0] }.joined(separator: " ")
}

func verify(_ pdf: PDFDocument, _ report: Report, _ count: Int, _ rules: String) {
    let source = report.source
    require(pdf.pageCount == count, "\(source): expected \(count) pages")
    var blocks = report.pages.flatMap { $0 }
    blocks[0] = report.title
    if report.clientFacing {
        require(blocks[1].hasPrefix("**Version:** "), "\(source): expected the version line under the title")
        blocks.remove(at: 1)
        if report is Sample { blocks.removeFirst() }  // its title runs in the header
    }
    let expected = words(blocks.map(printedBlock).joined(separator: "\n"))
    let printed = (0..<count).map { p -> String in
        let text = pdf.page(at: p)!.string ?? ""
        return text.split(separator: "\n").dropFirst().dropLast().joined(separator: "\n")
    }.joined(separator: "\n")
    let actual = words(printed)
    let diff = Set(expected.keys).union(actual.keys).filter { expected[$0] != actual[$0] }
    require(diff.isEmpty, "\(source): PDF text differs from Markdown: \(diff.sorted().prefix(12))")
    do {
        let contact = blocks.first { $0.hasPrefix("**Contact:** ") }!
        let line = String(contact.dropFirst("**Contact:** ".count))
        require(rules.contains(line), "\(source): check contact details against AGENTS.md")
        let mail = "mailto:" + line.components(separatedBy: " · ").last!
        let last = pdf.page(at: count-1)!
        require(last.annotations.contains { ($0.action as? PDFActionURL)?.url?.absoluteString == mail },
                "\(source): missing contact link on the last page")
        if report is Guide || report is Infographic || report is Introduction || report is HealthCenter {
            require(last.annotations.contains {
                ($0.action as? PDFActionURL)?.url?.absoluteString == mail + "?subject=Discovery%20call"
            }, "\(source): missing discovery link")
        }
    }
    if report is Technical {
        let targets = captures(#"\]\(#[^)]+\) \| (\d+) \|"#, in: report.markdown).map { Int($0[0])! }
        let links = pdf.page(at: 1)!.annotations.compactMap { ($0.action as? PDFActionGoTo)?.destination.page }
        require(pdf.outlineRoot?.numberOfChildren == count && links.map { pdf.index(for: $0)+1 } == targets,
                "\(source): check PDF bookmarks and contents links")
    }
}

// Rebuilding a PDF changes its creation timestamp. Compare what readers see
// and where links lead instead of replacing files for metadata changes alone.
private func destinations(_ pdf: PDFDocument, _ page: PDFPage) -> [String] {
    page.annotations.map { link in
        if let action = link.action as? PDFActionGoTo, let target = action.destination.page {
            return "\(link.bounds) \(pdf.index(for: target)) \(action.destination.point)"
        }
        return "\(link.bounds) \((link.action as? PDFActionURL)?.url?.absoluteString ?? "")"
    }
}

func matches(_ saved: PDFDocument?, _ built: PDFDocument) -> Bool {
    guard let saved = saved, saved.pageCount == built.pageCount,
          saved.outlineRoot?.numberOfChildren == built.outlineRoot?.numberOfChildren else { return false }
    let size = NSSize(width: 816, height: 1056)
    for p in 0..<built.pageCount {
        let a = saved.page(at: p)!, b = built.page(at: p)!
        guard a.string == b.string, destinations(saved, a) == destinations(built, b),
              a.thumbnail(of: size, for: .mediaBox).tiffRepresentation ==
              b.thumbnail(of: size, for: .mediaBox).tiffRepresentation else { return false }
    }
    return true
}
