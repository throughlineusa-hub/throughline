import AppKit

// The main heading is the reader's question; the document title runs in the header.
final class Guide: Report {
    override func drawPages() {
        for (page, blocks) in pages.enumerated() {
            beginPage(page+1, title)
            let content = page == 0 ? Array(blocks.dropFirst(2)) : blocks
            var top: CGFloat = 76
            if page == 0 {
                top += text(title, left, top, width, 13, 17, teal, bold) + 4
                top += text(blocks[1], left, top, width, 10, 14, muted) + 16
            }
            drawing = false
            let base = layout(content, top, 0)
            let gap = (723-base) / (layout(content, top, 1)-base)
            require(gap >= 4, "\(source): page \(page+1) too full")
            drawing = true
            _ = layout(content, top, gap)
            endPage()
        }
    }

    private func layout(_ blocks: [String], _ top: CGFloat, _ gap: CGFloat) -> CGFloat {
        var y = top
        for s in blocks {
            if s.hasPrefix("## ") {
                y += text(heading(s), left, y, width, 26, 34, ink, serif)
            } else if s.hasPrefix("### ") {
                y += 2 * gap
                box(left, y, width, 0.7, rule)
                y += gap + text(heading(s), left, y+gap, width, 15, 20, ink, bold)
            } else {
                y += gap
                let contact = s.hasPrefix("**Contact:")
                y += text(s, left, y, width, contact ? 11 : 12.4, contact ? 15 : 17.5)
            }
        }
        return y
    }
}

final class Infographic: Report {
    override func drawPages() {
        let b = pages[0]
        require(b.count == 13, "\(source): check infographic sections")
        beginPage(1, title)
        text(title, left, 77, width, 14, 18, teal, bold)
        text(b[1], left, 100, width, 10, 13, muted)
        text(heading(b[2]), left, 127, width, 29, 38, ink, serif)
        text(b[3], left, 172, width, 11, 15)
        let rows = tableCells(b[4])
        require(rows.count == 4 && rows.allSatisfy { $0.count == 3 }, "Expected two months and three measures")
        for (i, r) in rows.enumerated() {
            let y = CGFloat([205, 235, 286, 337][i])
            box(left, y, width, 0.7, rule)
            for col in r.indices {
                let x = [left, 316, 454][col]
                let w: CGFloat = col == 0 ? 255 : 112
                let size: CGFloat = i == 0 ? 10 : (col == 0 ? 13 : 17)
                require(text(r[col], x, y+7, w, size, 21, ink, bold) <= 22, "Infographic cell wraps")
                if i > 0 && col > 0 {
                    // Revenue uses a common 100k axis; both margin rows use 0–100%.
                    let value = Double(r[col].filter { $0.isNumber || $0 == "." })!
                    let ratio = value / (i == 1 ? 100000 : 100)
                    require((0...1).contains(ratio), "Infographic value exceeds scale")
                    box(x, y+33, w, 5, pale)
                    box(x, y+33, w*ratio, 5, i == 3 ? color(0xB35421) : teal)
                }
            }
        }
        text(heading(b[5]), left, 403, width, 20, 26, ink, serif)
        for i in 0..<3 {
            let y = 445 + CGFloat(i)*61
            box(left, y, 3, 41, teal)
            require(text(b[i+6], left+14, y, width-14, 11.6, 15) <= 46, "Infographic step wraps")
        }
        box(left, 627, width, 0.7, rule)
        text(heading(b[9]), left, 637, width, 15, 19, ink, bold)
        require(text(b[10], left, 661, width, 11.5, 15) <= 31, "Review description wraps")
        text(b[11], left, 698, width, 12, 16)
        text(b[12], left, 720, width, 11, 15)
        endPage()
    }
}
