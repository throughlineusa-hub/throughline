import AppKit

// One page for a named health center. It has no example figures.
final class HealthCenter: Report {
    override func drawPages() {
        let b = pages[0]
        require(pages.count == 1 && b.count == 13, "\(source): check health center sections, found \(b.count)")
        beginPage(1, title)
        func fit(_ bottom: CGFloat, _ top: CGFloat, _ height: CGFloat) {
            require(top + height <= bottom, "\(source): shorten the block at \(top) pt")
        }
        fit(102, 78, text(title, left, 78, width, 13, 18, teal, bold))
        fit(152, 106, text(heading(b[2]), left, 106, width, 28.5, 40, ink, serif, -0.4))
        fit(226, 162, text(b[3], left, 162, 440, 14.5, 20))
        box(left, 236, width, 0.8, rule)
        fit(284, 252, text(heading(b[4]), left, 252, width, 21, 27, ink, serif))
        fit(308, 287, text(b[5], left, 287, width, 13, 18))
        journey(b[6], 317)
        fit(438, 419, text(b[7], left, 419, width, 12.2, 17))
        box(left, 449, width, 0.8, rule)
        fit(496, 464, text(heading(b[8]), left, 464, width, 21, 27, ink, serif))
        fit(630, 505, points(b[9], 505, 11))
        box(left, 643, width, 0.8, rule)
        fit(682, 656, text(heading(b[10]), left, 656, width, 17, 22, teal, bold))
        fit(720, 684, text(b[11], left, 684, width, 12.5, 17))
        fit(742, 724, text(b[12], left, 724, width, 11.8, 16))
        endPage()
    }

    // The steps of a visit, joined by one line. Icons are drawn here; the words come from the Markdown.
    private func journey(_ block: String, _ top: CGFloat) {
        let rows = tableCells(block)
        require(rows.count == 2 && rows.allSatisfy { $0.count == 5 }, "\(source): expected five visit steps")
        let step = width/5, r: CGFloat = 20, cy = top+r
        box(left+step/2, cy-1, width-step, 2, rule)
        for i in 0..<5 {
            let cx = left+step*(CGFloat(i)+0.5)
            ctx.setFillColor(NSColor.white.cgColor)
            ctx.fillEllipse(in: CGRect(x: cx-r-4, y: 792-cy-r-4, width: 2*r+8, height: 2*r+8))
            ctx.setFillColor(teal.cgColor)
            ctx.fillEllipse(in: CGRect(x: cx-r, y: 792-cy-r, width: 2*r, height: 2*r))
            icon(i, cx, cy)
            require(text(rows[0][i], cx-step/2, top+46, step, 11.4, 15, teal, bold, 0, .center) <= 15, "\(source): shorten step \(i+1)")
            require(text(rows[1][i], cx-step/2+4, top+62, step-8, 10.4, 13.5, body, regular, 0, .center) <= 28, "\(source): shorten question \(i+1)")
        }
    }

    private func icon(_ i: Int, _ cx: CGFloat, _ cy: CGFloat) {
        ctx.setStrokeColor(NSColor.white.cgColor)
        ctx.setFillColor(NSColor.white.cgColor)
        ctx.setLineWidth(1.7)
        ctx.setLineCap(.round)
        ctx.setLineJoin(.round)
        func line(_ p: [(CGFloat, CGFloat)]) {
            ctx.addLines(between: p.map { CGPoint(x: cx+$0.0, y: 792-cy-$0.1) })
            ctx.strokePath()
        }
        func frame(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) {
            ctx.addPath(CGPath(roundedRect: CGRect(x: cx+x, y: 792-cy-y-h, width: w, height: h), cornerWidth: 2, cornerHeight: 2, transform: nil))
            ctx.strokePath()
        }
        switch i {
        case 0: // calendar
            frame(-9, -7, 18, 16)
            line([(-9, -2), (9, -2)]); line([(-4, -10), (-4, -6)]); line([(4, -10), (4, -6)])
            line([(-3, 3.5), (-0.5, 6), (4, 1)])
        case 1: // clipboard
            frame(-7.5, -8, 15, 18)
            ctx.fill(CGRect(x: cx-3.5, y: 792-cy+6.5, width: 7, height: 4))
            line([(-3.5, -1), (3.5, -1)]); line([(-3.5, 3), (3.5, 3)]); line([(-3.5, 6.5), (1, 6.5)])
        case 2: // medical cross
            ctx.fill(CGRect(x: cx-3, y: 792-cy-9.5, width: 6, height: 19))
            ctx.fill(CGRect(x: cx-9.5, y: 792-cy-3, width: 19, height: 6))
        case 3: // paperwork, done
            line([(-7, 9.5), (-7, -9.5), (3, -9.5), (7, -5.5), (7, 9.5), (-7, 9.5)])
            line([(-3.5, 1.5), (-1, 4), (4, -2)])
        default: // phone message
            line([(-9.5, -7.5), (9.5, -7.5), (9.5, 4.5), (-1, 4.5), (-5.5, 9), (-5.5, 4.5), (-9.5, 4.5), (-9.5, -7.5)])
            line([(-5, -3.2), (5, -3.2)]); line([(-5, 0.6), (2, 0.6)])
        }
    }
}
