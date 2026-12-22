import AppKit

// One signed page: package and dates first, then what is in, what is out and what happens with a new request.
final class Sample: Report {
    override func drawPages() {
        let blocks = pages[0]
        beginPage(1, title)
        drawing = false
        let base = layout(blocks, 0)
        let gap = min(16, (736-base) / (layout(blocks, 1)-base))
        require(gap >= 4, "\(source): page too full")
        drawing = true
        _ = layout(blocks, gap)
        endPage()
    }

    private func layout(_ blocks: [String], _ gap: CGFloat) -> CGFloat {
        var y: CGFloat = 72
        for s in blocks.dropFirst(2) {
            if s.hasPrefix("## ") {
                y += text(heading(s), left, y, width, 27, 35, ink, serif)
            } else if s.hasPrefix("### ") {
                y += 1.5*gap + text(heading(s), left, y+1.5*gap, width, 15, 20, ink, bold)
            } else if s.hasPrefix("| Package") {
                y += gap + facts(s, y+gap)
            } else if s.hasPrefix("|") {
                y += gap + columns(s, y+gap)
            } else if s.hasPrefix("- ") {
                y += 0.5*gap + points(s, y+0.5*gap, 0.6*gap)
            } else if s.hasPrefix("**Contact:") {
                y += gap
                box(left, y, width, 0.7, rule)
                y += 7 + text(s, left, y+7, width, 10.5, 14, muted)
            } else {
                y += 0.6*gap + text(s, left, y+0.6*gap, width, 12.2, 16.5)
            }
        }
        return y
    }

    private func facts(_ s: String, _ top: CGFloat) -> CGFloat {
        let rows = tableCells(s)
        require(rows.count == 2 && rows[1].count == 4, "\(source): expected a package and three dates")
        box(left, top, width, 48, light)
        for i in 0..<4 {
            text(rows[0][i], left+12+CGFloat(i)*128, top+7, 118, 10, 13, teal, bold)
            require(text(rows[1][i], left+12+CGFloat(i)*128, top+22, 122, 13.5, 18, ink, bold) <= 19, "\(source): \(rows[1][i]) wraps")
        }
        return 48
    }

    private func columns(_ s: String, _ top: CGFloat) -> CGFloat {
        var y = top
        for (i, row) in tableCells(s).enumerated() {
            require(row.count == 2, "\(source): expected two columns")
            let h = zip(row, [left, 316]).map { cell, x in
                text(cell, x, y+4, 246, i == 0 ? 11.5 : 12, 15.5, i == 0 ? teal : body, i == 0 ? bold : regular)
            }.max()! + 8
            y += h
            box(left, y, width, 0.6, rule)
        }
        return y-top
    }
}
