import AppKit
import PDFKit

final class Technical: Report {
    override var keepEndingsTogether: Bool { true }
    private let sections = [
        "Proposed design", "Document guide", "Scope", "System context", "System model",
        "Operating requirements", "Components and AI", "Data model", "Development",
        "Build process", "Quality assurance", "Client acceptance"
    ]
    private lazy var headings = pages.map { heading($0[0]) }
    private var tocLinks: [(CGRect, String, Int)] = []
    private var titles: [String: (Int, CGFloat)] = [:]

    override func drawPages() {
        require(pages.count == sections.count, "\(source): expected 12 pages separated by ---")
        for p in pages.indices {
            // Measure two spacings to distribute the available height without shrinking the type.
            drawing = false
            let base = layout(p, 10, 6)
            let step = layout(p, 11, 6.75) - base
            let gap = max(7, min(p == 0 ? 28 : 19, 10 + (719 - base) / step))
            drawing = true
            beginPage(p+1, sections[p])
            titles[headings[p]] = (p, 0)
            if p != 0 {
                require(text(headings[p], left, 70, width, 27, 36, ink, serif) <= 37,
                        "\(source): page \(p+1) title wraps")
            }
            let bottom = layout(p, gap, 6 + (gap-10) * 0.75)
            require(bottom <= 737, "\(source): page \(p+1) overflows")
            endPage()
        }
    }

    private func cover(_ gap: CGFloat) -> CGFloat {
        let blocks = pages[0]
        let parts = title.components(separatedBy: " & ")
        let fields = blocks[1].components(separatedBy: " · ")
        require(blocks.count == 11 && parts.count == 2 && fields.count == 3, "\(source): check cover structure")
        text(parts[0], left, 80, width, 34, 42, ink, serif, -0.45)
        text("& " + parts[1], left, 122, width, 34, 42, teal, serif, -0.45)
        box(414, 83, 0.7, 84, rule)
        for (i, field) in fields.enumerated() {
            let pair = field.components(separatedBy: "**")
            let top = 79 + CGFloat(i)*32
            text(String(pair[1].dropLast()).uppercased(), 435, top, 131, 8.3, 11, teal, bold, 0.9)
            text(pair[2].trimmingCharacters(in: .whitespaces), 435, top+11.5, 131, 10.9, 14.5, ink)
        }
        var y = 170 + 1.3*gap
        y += text(blocks[2], left, y, width, 13.5, 19.5, ink) + gap*0.45
        y += text(blocks[3], left, y, width, 11.25, 16.5, muted) + gap*1.38
        y += text(heading(blocks[4]), left, y, width, 18.5, 24, ink, serif) + gap*0.35
        y += text(blocks[5], left, y, width, 11.8, 17) + gap*0.75
        for i in 6...8 {
            box(left, y, width, i == 6 ? 0.85 : 0.55, rule)
            y += gap*0.7
            y += pair(0, blocks[i], y) + gap*0.7
        }
        box(left, y, width, 0.7, rule)
        y += gap*1.12
        y += text(heading(blocks[9]), left, y, width, 18.5, 24, ink, serif) + gap*0.4
        return y + text(blocks[10], left, y, width, 11.8, 17)
    }

    private func paired(_ p: Int, _ block: String) -> Bool {
        guard block.hasPrefix("**") else { return false }
        switch p {
        case 2, 4: return true
        case 9: return block.hasPrefix("**Versioned inputs") || block.hasPrefix("**Release candidate")
        case 11: return ["**Before launch", "**During operation", "**At handover"].contains { block.hasPrefix($0) }
        default: return false
        }
    }

    private func pair(_ p: Int, _ block: String, _ y: CGFloat) -> CGFloat {
        let chunks = block.components(separatedBy: "**")
        let value = chunks.dropFirst(2).joined(separator: "**").trimmingCharacters(in: .whitespaces)
        let col: CGFloat = p == 0 ? 184 : 158
        let a = text(chunks[1], left, y, p == 0 ? 136 : col-19, p == 0 ? 12.5 : 11.4, p == 0 ? 17 : 15.6, teal, bold)
        let b = text(value, left+col, y, width-col, p == 0 ? 11.8 : 11.35, p == 0 ? 17 : 15.6)
        return max(a, b)
    }

    private func layout(_ p: Int, _ gap: CGFloat, _ padding: CGFloat) -> CGFloat {
        if p == 0 { return cover(gap) }
        var y: CGFloat = 116
        let blocks = pages[p]
        for i in 1..<blocks.count {
            let b = blocks[i], prev = blocks[i-1]
            if i > 1 {
                if paired(p, b) && paired(p, prev) {
                    y += 0.8*gap
                    box(left, y, width, 0.55, rule)
                    y += 0.8*gap
                } else if b.hasPrefix("#") {
                    y += 1.27*gap + 3
                } else if prev.hasPrefix("#") {
                    y += 0.47*gap + 1.5
                } else {
                    y += gap
                }
            }
            if b.hasPrefix("#") {
                if drawing { titles[heading(b)] = (p, y-16) }
                y += text(heading(b), left, y, width, 16, 21, ink, serif)
            } else if b.hasPrefix("| ") {
                y += p == 1 ? contents(b, y) : table(b, y, p, padding)
            } else if b.hasPrefix("```mermaid") {
                y += diagram(b, y, p)
            } else if b.hasPrefix("**Contact:") {
                box(left, y, width, 0.65, rule)
                y += 11
                y += text(b, left, y, width, 11, 15, muted)
            } else if i > 1 && paired(p, b) {
                y += pair(p, b, y)
            } else {
                y += text(b, left, y, width, 11.35, 15.6, i == 1 ? muted : body)
            }
        }
        return y
    }

    private func table(_ block: String, _ top: CGFloat, _ p: Int, _ padding: CGFloat) -> CGFloat {
        let rows = tableCells(block)
        let metrics = rows[0].last == "Missing share"
        let widths: [CGFloat]
        switch p {
        case 2: widths = [150, 370]
        case 3: widths = [152, 368]
        case 4: widths = [132, 93, 104, 191]
        case 5: widths = [124, 396]
        case 6: widths = rows[0].count == 2 ? [129, 391] : [87, 207, 226]
        case 7: widths = [81, 155, 284]
        case 8: widths = [96, 209, 215]
        case 9: widths = [73, 149, 112, 186]
        case 10: widths = [184, 336]
        default: widths = [160, 360]
        }
        let rates = metrics ? rows.dropFirst().map { CGFloat(Double($0.last!.dropLast())!) } : []
        let maxRate = rates.max() ?? 0
        var y = top
        for (r, row) in rows.enumerated() {
            require(row.count == widths.count, "\(source): check table columns on page \(p+1)")
            let size: CGFloat = r == 0 ? 9.7 : (widths.count == 3 ? 10.65 : 10.95)
            let lead: CGFloat = r == 0 ? 12.5 : (widths.count == 3 ? 14 : 14.5)
            let pad: CGFloat = r == 0 ? 6.5 : padding
            let heights = row.enumerated().map { j, cell in
                text(cell, 0, 0, widths[j]-16, size, lead, body, r == 0 || j == 0 ? bold : regular, measure: true)
            }
            let rowH = heights.max()! + pad*2
            if r == 0 { box(left, y, width, rowH, light) }
            var x = left
            for (j, cell) in row.enumerated() {
                if metrics && j == 3 && r > 0 && maxRate > 0 {
                    box(x+8, y+rowH/2-4, 129, 8, light)
                    box(x+8, y+rowH/2-4, 129*rates[r-1]/maxRate, 8, r == 1 ? blueGray : teal)
                }
                let face = r == 0 || j == 0 || (metrics && j == 3) ? bold : regular
                text(cell, x+8, y+pad, widths[j]-16, size, lead,
                     r == 0 ? teal : (j == 0 ? ink : body), face, 0, metrics && j > 0 ? .right : .left)
                x += widths[j]
            }
            y += rowH
            box(left, y, width, 0.6, rule)
        }
        return y-top
    }

    private func contents(_ block: String, _ top: CGFloat) -> CGFloat {
        var y = top
        for (r, row) in tableCells(block).enumerated() {
            if r == 0 {
                text(row[0], left+9, y+3, 380, 9.5, 13, muted, bold)
                text(row[1], left+432, y+3, 78, 9.5, 13, muted, bold, 0, .right)
                y += 22
                continue
            }
            let label = String(row[0].dropFirst().prefix { $0 != "]" })
            let number = label.split(separator: " ")[0]
            let level = number.hasSuffix(".") ? 0 : number.filter { $0 == "." }.count
            let h: CGFloat = level == 0 ? 34 : 27.5
            if level == 0 { box(left, y, width, h, light) }
            let x = left+9+CGFloat(level)*17
            text(label, x, y+(h-14)/2, 484-18*CGFloat(level), level == 0 ? 11.8 : 11.1, 14,
                 level == 0 ? ink : body, level == 0 ? bold : regular)
            text(row[1], left+432, y+(h-14)/2, 78, 10.7, 14, teal, bold, 0, .right)
            if drawing {
                tocLinks.append((CGRect(x: left, y: 792-y-h, width: width, height: h), label, Int(row[1])!-1))
            }
            y += h
            box(left, y, width, 0.45, rule)
        }
        return y-top
    }

    override func addNavigation(_ pdf: PDFDocument) {
        let root = PDFOutline()
        for p in pages.indices {
            let outline = PDFOutline()
            outline.label = headings[p]
            outline.destination = PDFDestination(page: pdf.page(at: p)!, at: CGPoint(x: 0, y: 792))
            root.insertChild(outline, at: p)
        }
        pdf.outlineRoot = root
        require(tocLinks.count == 17, "\(source): expected 17 contents links")
        for (bounds, label, p) in tocLinks {
            guard let target = titles[label], target.0 == p else { fatalError("Bad target: \(label)") }
            let link = PDFAnnotation(bounds: bounds, forType: .link, withProperties: nil)
            let border = PDFBorder()
            border.lineWidth = 0
            link.border = border
            link.action = PDFActionGoTo(destination: PDFDestination(page: pdf.page(at: p)!, at: CGPoint(x: 0, y: 792-target.1)))
            pdf.page(at: 1)!.addAnnotation(link)
        }
    }
}
