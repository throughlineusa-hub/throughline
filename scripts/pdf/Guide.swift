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
                top += clientFacing ? 6 : text(blocks[1], left, top, width, 10, 14, muted) + 16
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
            } else if s.hasPrefix("> ") {
                y += gap + text(String(s.dropFirst(2)), left, y+gap, width, 15.5, 21, teal, bold)
            } else if s.hasPrefix("- ") {
                y += gap + points(s, y+gap, 0.7*gap)
            } else if s.hasPrefix("| 2026") {
                y += gap + chart(s, y+gap)
            } else if s.hasPrefix("| ") && tableCells(s).first?.count == 2 {
                y += gap + comparison(s, y+gap)
            } else if s.hasPrefix("| ") {
                y += gap + figures(s, y+gap)
            } else {
                y += gap
                let contact = s.hasPrefix("**Contact:")
                y += text(s, left, y, width, contact ? 11 : 12.4, contact ? 15 : 17.5)
            }
        }
        return y
    }

    private func comparison(_ block: String, _ top: CGFloat) -> CGFloat {
        var y = top
        let column = width / 2
        for (index, cells) in tableCells(block).enumerated() {
            require(cells.count == 2, "\(source): expected two comparison columns")
            if index == 0 { box(left, y, width, 0.9, teal) }
            let heights = cells.enumerated().map { i, cell in
                text(cell, left+6+CGFloat(i)*column, y+5, column-12, 11.4, 15,
                     index == 0 ? teal : body, index == 0 ? bold : regular)
            }
            y += (heights.max() ?? 0) + 10
            box(left, y, width, 0.6, rule)
        }
        return y-top
    }

    // Two rows of bars over one set of months. Each row has its own scale from zero, so no axis is shared.
    private func chart(_ s: String, _ top: CGFloat) -> CGFloat {
        let rows = tableCells(s)
        require(rows.count == 3 && rows.allSatisfy { $0.count == 7 }, "\(source): expected two measures over six months")
        let height: CGFloat = 46, step: CGFloat = 68
        var y = top
        for (r, row) in rows.dropFirst().enumerated() {
            let values = row.dropFirst().map { Double($0.filter { $0.isNumber || $0 == "." })! }
            let fill = r == 0 ? teal : color(0xB35421)
            text(row[0], left, y+22, 104, 11.5, 15, ink, bold)
            for (i, v) in values.enumerated() {
                let x = left+112+CGFloat(i)*step, h = height*CGFloat(v/values.max()!)
                box(x+7, y+15+height-h, 54, h, fill)
                text(row[i+1], x, y+height-h, step, 10.5, 13, ink, bold, 0, .center)
            }
            y += height+15
            box(left+112, y, 6*step, 0.7, blueGray)
            y += r == 0 ? 10 : 4
        }
        text(rows[0][0], left, y, 104, 10.5, 13, muted)
        for i in 1...6 { text(rows[0][i], left+112+CGFloat(i-1)*step, y, step, 10.5, 13, muted, regular, 0, .center) }
        return y+13-top
    }

    private func figures(_ s: String, _ top: CGFloat) -> CGFloat {
        let rows = tableCells(s)
        require(rows.count == 2 && rows.allSatisfy { $0.count == 3 }, "\(source): expected three figures with one label each")
        var height: CGFloat = 0
        for i in 0..<3 {
            let x = left+CGFloat(i)*176, tone = i == 2 ? color(0xB35421) : teal
            box(x, top, 3, 74, tone)
            require(text(rows[0][i], x+13, top, 155, 25, 32, tone, bold) <= 33, "\(source): figure wraps")
            height = max(height, 34 + text(rows[1][i], x+13, top+34, 145, 11.5, 15))
        }
        return max(height, 74)
    }
}

final class Infographic: Report {
    override func drawPages() {
        let b = pages[0]
        require(b.count == 13, "\(source): check infographic sections")
        beginPage(1, title)
        text(title, left, 77, width, 14, 18, teal, bold)
        text(heading(b[2]), left, 111, width, 29, 38, ink, serif)
        text(b[3], left, 160, width, 11, 15)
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
