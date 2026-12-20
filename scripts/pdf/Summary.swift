import AppKit

final class Summary: Report {
    override func drawPages() {
        require(pages.count == 2, "\(source): use one page break between the service overview and pilot")
        let cover = pages[0]
        let pilot = pages[1]
        require(cover.count >= 6, "\(source): check the cover fields and overview content")

        var coverSize: CGFloat = 11.6
        var coverGap: CGFloat = 7
        let overview = Array(cover.dropFirst(5))
        drawing = false
        while coverSize > 10.1 && content(overview, coverSize, coverGap, 171) > 754 {
            coverSize -= 0.1
        }
        while coverGap < 15 && content(overview, coverSize, coverGap + 1, 171) <= 754 {
            coverGap += 1
        }
        require(content(overview, coverSize, coverGap, 171) <= 754,
                "\(source): service overview is too long for page 1")

        drawing = true
        ctx.beginPDFPage(nil)
        NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: false)
        box(0, 0, 612, 792, .white)
        text(title, left, 32, 377, 28.5, 36, ink, bold)
        for i in 0..<3 { box(449+CGFloat(i)*6, 48-CGFloat(i)*4, 3.5, 9+CGFloat(i)*4, teal) }
        text("ThroughLine", 470, 38, 102, 15.5, 21, ink, bold)
        require(text(cover[1], left, 76, width, 10.5, 14, muted) <= 14, "Revision details wrap")
        box(left, 99, width, 0.85, rule)
        for i in 2...4 {
            let pair = cover[i].components(separatedBy: "**")
            require(pair.count == 3, "\(source): check project title and prepared-for/by fields")
            let y = 108 + CGFloat(i-2)*18
            text(pair[1], left, y, 102, 11.1, 15, ink, bold)
            require(text(pair[2].trimmingCharacters(in: .whitespaces), 151, y, 415, 11.1, 15) <= 15,
                    "\(source): shorten the \(pair[1]) field to one line")
        }
        box(left, 167, width, 0.7, rule)
        _ = content(overview, coverSize, coverGap, 171)
        endPage()

        var pilotSize: CGFloat = 11.2
        var pilotGap: CGFloat = 7
        drawing = false
        while pilotSize > 10.1 && content(pilot, pilotSize, pilotGap, 116) > 735 {
            pilotSize -= 0.1
        }
        while pilotGap < 15 && content(pilot, pilotSize, pilotGap + 1, 116) <= 735 {
            pilotGap += 1
        }
        require(content(pilot, pilotSize, pilotGap, 116) <= 735,
                "\(source): pilot, measures and cost are too long for page 2")
        drawing = true
        beginPage(2, "Pilot and value")
        _ = content(pilot, pilotSize, pilotGap, 116)
        endPage()
    }

    private func content(_ blocks: [String], _ size: CGFloat, _ gap: CGFloat, _ top: CGFloat) -> CGFloat {
        let lead = size*1.32
        var y = top
        for line in blocks {
            if line.hasPrefix("## ") {
                y += gap
                y += text(heading(line), left, y, width, 14.3, 18.6, ink, bold) + 4
            } else if line.hasPrefix("- ") {
                // Consecutive Markdown list items share one paragraph block.
                for item in String(line.dropFirst(2)).components(separatedBy: "\n- ") {
                    box(49, y+6, 4, 4, teal)
                    y += text(item, 62, y, 502, size, lead) + 3
                }
            } else if line.hasPrefix("**Contact:") {
                y += gap
                box(left, y, width, 0.7, rule)
                y += 9
                y += text(line, left, y, width, 10.7, 14, muted)
            } else {
                if line.hasPrefix("**Pilot terms:") { y += gap*0.4 }
                y += text(line, left, y, width, size, lead) + 5
            }
        }
        return y
    }
}
