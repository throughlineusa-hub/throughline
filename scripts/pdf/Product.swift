import AppKit

final class Product: Report {
    override func drawPages() {
        require(rows.count == 31, "\(source): check the section and example counts")
        beginPage(1, "The service")
        text(title, left, 70, width, 27, 36, ink, serif)
        require(text(rows[1], left, 111, width, 10.7, 14.5, muted) <= 15, "Revision details wrap")
        drawing = false
        let base = service(0)
        let gap = (721-base) / (service(1)-base)
        require(gap >= 5, "\(source): page 1 too full")
        drawing = true
        _ = service(gap)
        endPage()

        beginPage(2, "Applications")
        text(rows[13], left, 70, width, 27, 36, ink, serif)
        var y = 124 + text(rows[14], left, 113, width, 10.8, 14.5, muted)
        let examples = stride(from: 15, through: 25, by: 2)
        drawing = false
        let total = examples.reduce(CGFloat(0)) { $0 + application($1, 0) }
        let space = (730 - y - total - delivery(0)) / 6
        require(space >= 3, "\(source): page 2 too full")
        drawing = true
        for i in examples { y += application(i, y) + space }
        _ = delivery(y)
        endPage()
    }

    private func service(_ gap: CGFloat) -> CGFloat {
        var y: CGFloat = 137
        y += text(rows[2], left, y, width, 10.8, 14.5, muted)
        for group in [3...5, 6...8, 9...12] {
            y += gap
            box(left, y, width, 0.7, rule)
            y += gap*0.87
            text(rows[group.lowerBound], left, y, 162, 14, 17, ink, serif)
            for r in group.dropFirst() {
                if r > group.lowerBound+1 { y += gap*0.8 }
                let parts = rows[r].components(separatedBy: "**")
                if parts.count == 3 && r != 5 {
                    y += text(parts[1], 226, y, 340, 11.1, 14.2, teal, bold) + 2
                    y += text(parts[2].trimmingCharacters(in: .whitespaces), 226, y, 340)
                } else {
                    y += text(rows[r], 226, y, 340)
                }
            }
        }
        return y
    }

    private func application(_ r: Int, _ top: CGFloat) -> CGFloat {
        let cols = rows[r].components(separatedBy: " | ")
        require(cols.count == 2, "\(source): use 'Maintenance topic | Question' for each example")
        box(left, top, width, 0.7, rule)
        let label = text(cols[0].uppercased(), left, top+8, 173, 8.5, 11, teal, bold, 0.8)
        let a = text(cols[1], left, top+12+label, 162, 14, 17, ink, serif) + label + 4
        let b = text(rows[r+1], 226, top+8, 340)
        return max(a, b) + 8
    }

    private func delivery(_ top: CGFloat) -> CGFloat {
        box(left, top, width, 0.7, rule)
        var y = top+9
        y += text(rows[27], left, y, width, 15.5, 20, ink, serif)
        for r in 28...30 {
            y += 6
            y += text(rows[r], left, y, width, 10.9, 14)
        }
        return y-top
    }
}
