import AppKit

final class Healthcare: Report {
    override func drawPages() {
        require(rows.count == 36, "\(source): check the pilot, wait table and market research sections")
        for p in 1...2 {
            let layout = p == 1 ? overview : pilot
            drawing = false
            let base = layout(0)
            let gap = (727-base) / (layout(1)-base)
            require(gap >= 5, "\(source): page \(p) too full")
            drawing = true
            beginPage(p, p == 1 ? title : "Pilot & market")
            _ = layout(gap)
            endPage()
        }
    }

    private func overview(_ gap: CGFloat) -> CGFloat {
        text(rows[2], left, 70, width, 28, 36, ink, serif)
        require(text(rows[1], left, 111, width, 10.7, 14.5, muted) <= 15, "Revision details wrap")
        var y: CGFloat = 138
        y += text(rows[3], left, y, width, 11.8, 16.5)
        for i in [4, 6, 8] {
            y += gap
            box(left, y, width, 0.7, rule)
            y += 8
            y += text(rows[i], left, y, width, 18, 23, ink, serif) + 4
            y += text(linkLabels(rows[i+1]), left, y, width, 11.2, 15.2)
        }
        y += gap
        let table = tableCells(rows[10...16].joined(separator: "\n"))
        let minutes = table.dropFirst().dropLast().compactMap { Int($0[1]) }
        let total = Int(table.last![1].replacingOccurrences(of: "**", with: ""))
        require(minutes.count == 4 && minutes.reduce(0, +) == total && minutes.min()! >= 0 && minutes.max()! > 0,
                "\(source): verify the four waiting times and their total")
        for (i, row) in table.enumerated() {
            let header = i == 0, detail = (1...4).contains(i)
            if !detail { box(left, y, width, 0.65, rule) }
            let size: CGFloat = header ? 9.5 : 10.5
            let face = header || i == 4 ? bold : regular
            let a = text(row[0], left, y+4, 276, size, 14, header ? teal : ink, face)
            if detail {
                let fraction = CGFloat(minutes[i-1]) / CGFloat(minutes.max()!)
                box(330, y+7, 163, 8, light)
                box(330, y+7, 163*fraction, 8, i == 4 ? teal : blueGray)
            }
            text(row[1], 501, y+4, 65, size, 14, header ? teal : ink, bold, 0, .right)
            y += a + 8
        }
        y += gap
        y += text(rows[17], left, y, width, 13.2, 18) + 6
        return y + text(rows[18], left, y, width, 11.2, 15.2)
    }

    private func pilot(_ gap: CGFloat) -> CGFloat {
        var y: CGFloat = 70
        y += text(rows[19], left, y, width, 26, 35, ink, serif)
        for i in [20, 21] {
            y += gap
            let parts = rows[i].components(separatedBy: "**")
            let head = parts[1].components(separatedBy: ": ")
            text(head[0].uppercased(), left, y+3, 89, 9, 12, teal, bold, 1)
            y += text(head[1], 143, y, 423, 13, 18, ink, bold) + 3
            y += text(parts[2].trimmingCharacters(in: .whitespaces), 143, y, 423, 11, 14.7)
        }
        for i in [22, 24, 26, 32] {
            y += gap
            box(left, y, width, 0.7, rule)
            y += 7
            y += text(rows[i], left, y, width, 16.5, 21, ink, serif) + 4
            y += text(rows[i+1], left, y, width, 10.9, 14.5)
            if i == 26 {
                y += 9
                for j in 0..<3 {
                    let x = left + CGFloat(j)*177
                    let parts = rows[28+j].components(separatedBy: "**")
                    text(parts[1], x, y, 166, 18, 23, teal, bold)
                    let label = parts[2].trimmingCharacters(in: .whitespaces).uppercased()
                    text(label, x, y+23, 166, 8.6, 12, muted, bold, 0.8)
                }
                y += 43
                y += text(rows[31], left, y, width, 10.5, 14, muted)
            }
        }
        y += gap
        y += text(linkLabels(rows[34]), left, y, width, 9.2, 12, teal, bold)
        y += gap
        box(left, y, width, 0.7, rule)
        y += 9
        return y + text(rows[35], left, y, width, 10.7, 14, muted)
    }
}
