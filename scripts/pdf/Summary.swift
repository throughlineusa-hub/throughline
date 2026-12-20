import AppKit

final class Summary: Report {
    override func drawPages() {
        ctx.beginPDFPage(nil)
        NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: false)
        box(0, 0, 612, 792, .white)
        text(title, left, 32, 377, 28.5, 36, ink, bold)
        for i in 0..<3 { box(449+CGFloat(i)*6, 48-CGFloat(i)*4, 3.5, 9+CGFloat(i)*4, teal) }
        text("ThroughLine", 470, 38, 102, 15.5, 21, ink, bold)
        require(text(rows[1], left, 76, width, 10.5, 14, muted) <= 14, "Revision details wrap")
        box(left, 99, width, 0.85, rule)
        for i in 2...4 {
            let pair = rows[i].components(separatedBy: "**")
            let y = 108 + CGFloat(i-2)*18
            text(pair[1], left, y, 102, 11.1, 15, ink, bold)
            require(text(pair[2].trimmingCharacters(in: .whitespaces), 151, y, 415, 11.1, 15) <= 15,
                    "\(source): shorten the \(pair[1]) field to one line")
        }
        box(left, 167, width, 0.7, rule)
        drawing = false
        var size: CGFloat = 11.8
        var gap: CGFloat = 8
        while size > 10.5 && content(size, gap) > 754 { size -= 0.1 }
        while gap < 17 && content(size, gap+1) <= 754 { gap += 1 }
        drawing = true
        require(content(size, gap) <= 754, "\(source): executive summary too long for one page")
        endPage()
    }

    private func content(_ size: CGFloat, _ gap: CGFloat) -> CGFloat {
        let lead = size*1.32
        var y: CGFloat = 171
        for line in markdown.split(separator: "\n").dropFirst(5) {
            let s = String(line)
            if s.hasPrefix("## ") {
                y += gap
                y += text(heading(s), left, y, width, 14.3, 18.6, ink, bold) + 4
            } else if s.hasPrefix("- ") {
                box(49, y+6, 4, 4, teal)
                y += text(String(s.dropFirst(2)), 62, y, 502, size, lead) + 3
            } else if s.hasPrefix("**Contact:") {
                y += gap
                box(left, y, width, 0.7, rule)
                y += 9
                y += text(s, left, y, width, 10.7, 14, muted)
            } else {
                if s.hasPrefix("**Next step:") { y += gap }
                y += text(s, left, y, width, size, lead) + 5
            }
        }
        return y
    }
}
