import AppKit

// A short introduction with a single comparison on a common $100 scale.
final class Introduction: Report {
    override func drawPages() {
        let b = pages[0]
        require(pages.count == 1 && b.count == 14, "\(source): check introduction sections")
        beginPage(1, title)
        func fit(_ bottom: CGFloat, _ top: CGFloat, _ height: CGFloat) {
            require(top + height <= bottom, "\(source): shorten the block at \(top) pt")
        }
        fit(100, 76, text(title, left, 76, width, 13, 18, teal, bold))
        fit(149, 102, text(heading(b[2]), left, 102, width, 31, 40, ink, serif, -0.4))
        fit(218, 155, text(b[3], left, 155, width, 14.5, 20))

        box(left, 234, width, 0.8, rule)
        fit(269, 245, text(b[5], left, 245, width, 11, 15, muted))
        fit(301, 270, text(heading(b[4]), left, 270, width, 21, 27, ink, serif))
        fit(362, 309, text(b[6], left, 309, 302, 12.6, 17))
        fit(435, 374, text(b[8], left, 374, 302, 12.6, 17))
        let rows = tableCells(b[7])
        require(rows.count == 2 && rows.allSatisfy { $0.count == 2 }, "\(source): expected two months")
        for i in 0..<2 {
            let x = left+330, y = 308+CGFloat(i)*62
            let amount = rows[1][i]
            guard let dollars = Int(amount.dropFirst()), (0...100).contains(dollars) else {
                require(false, "\(source): invalid amount per hundred")
                return
            }
            fit(y+31, y+7, text(rows[0][i], x, y+7, 100, 13, 17, muted, bold))
            fit(y+31, y, text(amount, x+100, y, 90, 23, 29, ink, bold, 0, .right))
            box(x, y+34, 190, 8, pale)
            box(x, y+34, 1.9*CGFloat(dollars), 8, i == 0 ? teal : color(0xB35421))
        }
        box(left, 447, width, 0.8, rule)
        fit(490, 460, text(heading(b[9]), left, 460, width, 21, 27, ink, serif))
        fit(625, 501, points(b[10], 501, 12))
        box(left, 638, width, 0.8, rule)
        fit(676, 650, text(heading(b[11]), left, 650, width, 17, 22, teal, bold))
        fit(717, 680, text(b[12], left, 680, width, 12.5, 17))
        fit(742, 722, text(b[13], left, 722, width, 11.8, 16))
        endPage()
    }
}
