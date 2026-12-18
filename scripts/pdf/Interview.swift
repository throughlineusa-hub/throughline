import AppKit

final class Interview: Report {
    override func drawPages() {
        require(pages.count == 2, "\(source): expected a page break before the follow-ups")
        for p in pages.indices {
            drawing = false
            let base = content(p, 0)
            let gap = (721-base) / (content(p, 1)-base)
            require(gap >= 2, "\(source): page \(p+1) too full")
            drawing = true
            beginPage(p+1, p == 0 ? "The conversation" : "Interviewer notes")
            text(heading(pages[p][0]), left, 70, width, 27, 36, ink, serif)
            _ = content(p, gap)
            endPage()
        }
    }

    private func notesTable(_ block: String, _ top: CGFloat, _ gap: CGFloat) -> CGFloat {
        var y = top
        for (i, cols) in tableCells(block).enumerated() {
            box(left, y, width, 0.6, rule)
            y += gap*0.5
            let a = text(cols[0], left, y, 97, 10.4, 13.5, i == 0 ? teal : ink, bold)
            let b = text(cols[1], 146, y, 420, 10.4, 13.5, i == 0 ? teal : body, i == 0 ? bold : regular)
            y += max(a, b) + gap*0.5
        }
        box(left, y, width, 0.6, rule)
        return y-top
    }

    private func content(_ p: Int, _ gap: CGFloat) -> CGFloat {
        let blocks = pages[p]
        var y: CGFloat = 114
        y += text(blocks[1], left, y, width, 10.9, 14.3, muted)
        for i in 2..<blocks.count {
            let s = blocks[i]
            let afterTitle = blocks[i-1].hasPrefix("###")
            if s.hasPrefix("###") {
                y += 1.4*gap
                if p == 0 {
                    box(left, y, width, 0.6, rule)
                    y += gap*0.65
                }
                let parts = heading(s).components(separatedBy: " (")
                if parts.count > 1 { text("("+parts[1], 421, y+3, 145, 10.6, 14, teal, bold, 0, .right) }
                y += text(parts[0], left, y, 375, p == 0 ? 15 : 14.5, p == 0 ? 19 : 18.5, ink, serif)
                y += gap*0.7
            } else if p == 0 && s.hasPrefix("**") {
                if !afterTitle { y += gap }
                let parts = s.components(separatedBy: "**")
                require(parts.count == 3, "\(source): use one bold question followed by optional prompts")
                let a = text(parts[1], left, y, 250, 11.2, 14.4, teal, bold)
                let b = text(parts[2].trimmingCharacters(in: .whitespaces), 314, y, 252, 10.9, 14.4)
                y += max(a, b)
            } else if s.hasPrefix("|") {
                y += gap
                y += notesTable(s, y, gap)
            } else {
                if !afterTitle { y += gap * (s.hasPrefix("**") ? 0.62 : 0.66) }
                y += text(s, left, y, width, p == 0 ? 11 : 10.6, p == 0 ? 14.4 : 13.7)
            }
        }
        return y
    }
}
