import AppKit
import PDFKit

func require(_ condition: Bool, _ message: String) {
    if !condition {
        fputs("PDF: \(message)\n", stderr)
        exit(1)
    }
}

func heading(_ line: String) -> String {
    String(line.drop(while: { $0 == "#" || $0 == " " }))
        .replacingOccurrences(of: "ThroughLine | ", with: "")
}

func tableCells(_ source: String) -> [[String]] {
    source.split(separator: "\n").enumerated().compactMap { i, row in
        i == 1 ? nil : row.split(separator: "|").map { $0.trimmingCharacters(in: .whitespaces) }
    }
}

func linkLabels(_ s: String) -> String {
    s.replacingOccurrences(of: #"\[([^\]\n]+)\]\([^)]+\)"#, with: "$1", options: .regularExpression)
}

// Capture printed labels and link targets without relying on a particular Markdown editor.
func captures(_ pattern: String, in s: String) -> [[String]] {
    let regex = try! NSRegularExpression(pattern: pattern)
    return regex.matches(in: s, range: NSRange(s.startIndex..., in: s)).map { match in
        (1..<match.numberOfRanges).map { (s as NSString).substring(with: match.range(at: $0)) }
    }
}

func color(_ hex: Int) -> NSColor {
    NSColor(srgbRed: CGFloat(hex >> 16) / 255, green: CGFloat(hex >> 8 & 255) / 255,
            blue: CGFloat(hex & 255) / 255, alpha: 1)
}

let ink = color(0x102F40), body = color(0x233F4B), teal = color(0x006B64)
let rule = color(0xC4D9D9), light = color(0xEBF5F2), muted = color(0x426371)
let pale = color(0xF1F6F7), blueGray = color(0x547985)
let regular = "Helvetica", bold = "Helvetica-Bold", serif = "Georgia"
let left: CGFloat = 46, width: CGFloat = 520

// Templates use points measured down from the top of a US Letter page.
class Report {
    let source: String
    let markdown: String
    let pages: [[String]]
    let title: String
    let ctx: CGContext
    private let buffer = NSMutableData()
    var drawing = true
    var keepEndingsTogether: Bool { false }
    // Drafts and IT documents print their version and status. A page for a client prints the month only.
    var clientFacing: Bool {
        let status = pages[0][1].components(separatedBy: "**Status:** ").last!
        return !status.contains("draft") && !status.contains("IT")
    }
    lazy var rows = markdown.split(separator: "\n").map { heading(String($0)) }
    lazy var revision = revisionLabel()

    required init(source: String) throws {
        self.source = source
        markdown = try String(contentsOfFile: source, encoding: .utf8)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        pages = markdown.components(separatedBy: "\n---\n").map {
            $0.trimmingCharacters(in: .whitespacesAndNewlines).components(separatedBy: "\n\n")
        }
        title = heading(pages[0][0])
        let metadata = [kCGPDFContextTitle as String: "ThroughLine | \(title)",
                        kCGPDFContextAuthor as String: "ThroughLine"]
        var media = CGRect(x: 0, y: 0, width: 612, height: 792)
        ctx = CGContext(consumer: CGDataConsumer(data: buffer)!, mediaBox: &media, metadata as CFDictionary)!
    }

    private func revisionLabel() -> String {
        let fields = pages[0][1].components(separatedBy: " · ")
        let labels = ["**Version:** ", "**Revision date:** ", "**Status:** "]
        require(fields.count == 3 && zip(fields, labels).allSatisfy { $0.hasPrefix($1) && $0.count > $1.count },
                "\(source): expected a version, revision date and status under the title")
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "MMMM d, yyyy"
        guard let date = formatter.date(from: String(fields[1].dropFirst(labels[1].count))) else {
            require(false, "\(source): use a date like December 18, 2026")
            return ""
        }
        if clientFacing {
            formatter.dateFormat = "MMMM yyyy"
            return formatter.string(from: date).uppercased()
        }
        formatter.dateFormat = "dd MMM yyyy"
        return "REV \(fields[0].dropFirst(labels[0].count))     /     \(formatter.string(from: date).uppercased())"
    }

    func box(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ fill: NSColor) {
        guard drawing else { return }
        ctx.setFillColor(fill.cgColor)
        ctx.fill(CGRect(x: x, y: 792-y-h, width: w, height: h))
    }

    // Return the same height for measuring a block and for drawing it.
    @discardableResult
    func text(_ source: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat,
              _ size: CGFloat = 11.1, _ lead: CGFloat = 14.2, _ col: NSColor = body,
              _ face: String = regular, _ kern: CGFloat = 0, _ align: NSTextAlignment = .left,
              measure: Bool = false) -> CGFloat {
        let s = linkLabels(source)
        let para = NSMutableParagraphStyle()
        para.minimumLineHeight = lead
        para.maximumLineHeight = lead
        para.alignment = align
        var display = s
        if keepEndingsTogether {
            para.lineBreakStrategy = .pushOut
            if w > 175 && s.count > 45 && s.last.map({ ".?!".contains($0) }) == true {
                var words = s.components(separatedBy: " ")
                var ending = words.removeLast()
                for _ in 0..<2 {
                    guard let word = words.last, ending.count < 14, !word.contains("*"),
                          let last = word.last, !".?!".contains(last) else { break }
                    ending = words.removeLast() + "\u{00a0}" + ending
                }
                display = (words + [ending]).joined(separator: " ")
            }
        }
        let a = NSMutableAttributedString()
        for (i, part) in display.components(separatedBy: "**").enumerated() {
            let style: [NSAttributedString.Key: Any] = [
                .font: NSFont(name: i % 2 == 1 ? bold : face, size: size)!,
                .foregroundColor: i % 2 == 1 ? teal : col,
                .paragraphStyle: para, .kern: kern
            ]
            a.append(NSAttributedString(string: part, attributes: style))
        }
        let opts: NSString.DrawingOptions = [.usesLineFragmentOrigin, .usesFontLeading]
        let h = ceil(a.boundingRect(with: NSSize(width: w, height: 1200), options: opts).height)
        if drawing && !measure {
            require(y + h <= 777 && x + w <= 612, "\(source): text outside page: \(s.prefix(50))")
            a.draw(with: NSRect(x: x, y: 792-y-h-1, width: w, height: h+1), options: opts)
        }
        return h
    }

    func beginPage(_ n: Int, _ label: String) {
        ctx.beginPDFPage(nil)
        NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: false)
        box(0, 0, 612, 792, .white)
        let no = String(format: "%02d", n)
        for i in 0..<3 { box(46+CGFloat(i)*7, 33-CGFloat(i)*5, 4, 12+CGFloat(i)*5, teal) }
        text("ThroughLine", 73, 22, 140, 19, 24, ink, bold, -0.5)
        text(no + "    /    " + label.uppercased(), 315, 30, 251, 8.5, 11, teal, bold, 0.8, .right)
        box(left, 58, width, 0.7, rule)
        box(left, 747, width, 0.7, rule)
        text("ThroughLine     /     " + title, left, 757, 340, 9, 12, muted)
        text(revision + "     /     " + no, 358, 757, 208, 8.4, 12, teal, bold, 0, .right)
    }

    // A list whose lines start with a bold label: label on the left, explanation on the right.
    func points(_ s: String, _ top: CGFloat, _ gap: CGFloat) -> CGFloat {
        var y = top
        for (i, line) in s.components(separatedBy: "\n").enumerated() {
            let parts = line.dropFirst(2).components(separatedBy: "**")
            require(line.hasPrefix("- **") && parts.count >= 3, "\(source): start each point with a bold label")
            if i > 0 { y += gap }
            let a = text(parts[1], left, y, 158, 12, 16, teal, bold)
            let b = text(parts.dropFirst(2).joined(separator: "**").trimmingCharacters(in: .whitespaces), left+170, y, width-170, 12, 16)
            y += max(a, b)
        }
        return y-top
    }

    func endPage() {
        NSGraphicsContext.current = nil
        ctx.endPDFPage()
    }

    func drawPages() { preconditionFailure("Select a report template") }
    func addNavigation(_ pdf: PDFDocument) {}

    private func addLink(_ label: String, _ target: String, to pdf: PDFDocument) {
        let matches = pdf.findString(label, withOptions: [])
        require(matches.count == 1, "\(source): expected exactly one link label: \(label)")
        let page = matches[0].pages[0]
        let link = PDFAnnotation(bounds: matches[0].bounds(for: page), forType: .link, withProperties: nil)
        let border = PDFBorder()
        border.lineWidth = 0
        link.border = border
        link.action = PDFActionURL(url: URL(string: target)!)
        page.addAnnotation(link)
    }

    func render() -> PDFDocument {
        drawPages()
        ctx.closePDF()
        let pdf = PDFDocument(data: buffer as Data)!
        addNavigation(pdf)
        for pair in captures(#"\[([^\]]+)\]\((https?://[^)]+)\)"#, in: markdown) {
            addLink(pair[0], pair[1], to: pdf)
        }
        _ = revision
        let contact = pages.last!.last!
        let address = contact.components(separatedBy: " · ").last!
        require(contact.hasPrefix("**Contact:** ") && address.contains("@"),
                "\(source): expected a final contact line with an email address")
        addLink(address, "mailto:" + address, to: pdf)
        // One invitation per page. The health center page uses its own approved wording.
        for invitation in ["Schedule a discovery call.", "Let’s find the right place to start."] where markdown.contains(invitation) {
            addLink(invitation, "mailto:" + address + "?subject=Discovery%20call", to: pdf)
        }
        return pdf
    }
}
