import AppKit

// These five diagrams use the report's approved coordinates and Markdown labels.
// When an arrow changes in the source, update its path here as well.
extension Technical {
    private func wire(_ points: [(CGFloat, CGFloat)]) {
        guard drawing else { return }
        ctx.setLineWidth(1.1)
        ctx.setStrokeColor(teal.cgColor)
        let path = points.map { CGPoint(x: $0.0, y: 792-$0.1) }
        ctx.beginPath()
        ctx.addLines(between: path)
        ctx.strokePath()
        let tip = path.last!, previous = path[path.count-2]
        let angle = atan2(tip.y-previous.y, tip.x-previous.x)
        ctx.setFillColor(teal.cgColor)
        ctx.move(to: tip)
        for turn: CGFloat in [-0.48, 0.48] {
            ctx.addLine(to: CGPoint(x: tip.x-6*cos(angle+turn), y: tip.y-6*sin(angle+turn)))
        }
        ctx.closePath()
        ctx.fillPath()
    }

    private func node(_ s: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat,
                      _ background: NSColor, _ ht: CGFloat = 31, _ size: CGFloat = 10.55) {
        box(x, y, w, ht, background)
        let tone: NSColor = background == teal || background == ink ? .white : ink
        let h = text(s, 0, 0, w-6, size, 13, tone, bold, 0, .center, measure: true)
        require(h <= ht-2, "\(source): diagram label too tall: \(s)")
        text(s, x+3, y+(ht-h)/2-0.2, w-6, size, 13, tone, bold, 0, .center)
    }

    func diagram(_ block: String, _ y: CGFloat, _ p: Int) -> CGFloat {
        let names = block.split(separator: "[").dropFirst().map { String($0.prefix { $0 != "]" }) }
        let edges = block.split(separator: "|", omittingEmptySubsequences: false)
        func caption(_ index: Int, _ x: CGFloat, _ dy: CGFloat, _ width: CGFloat) {
            text(String(edges[index*2+1]), x, y+dy, width, 9.1, 10.6, teal, bold, 0, .center)
        }
        switch p+1 {
        case 4: // System context
            require(names.count == 5 && edges.count == 11, "Check system context diagram")
            node(names[0], 46, y+10, 106, pale)
            node(names[2], 46, y+86, 106, pale)
            node(names[1], 245, y+46, 122, teal, 35, 10.4)
            node(names[3], 456, y+10, 110, ink)
            node(names[4], 456, y+86, 110, light)
            wire([(152,y+25.5), (231,y+25.5), (231,y+55), (241,y+55)])
            wire([(152,y+101.5), (231,y+101.5), (231,y+72), (241,y+72)])
            wire([(367,y+55), (381,y+55), (381,y+25.5), (452,y+25.5)])
            wire([(456,y+101.5), (381,y+101.5), (381,y+72), (371,y+72)])
            wire([(468,y+41), (468,y+82)])
            caption(0, 154, 1, 74)
            caption(1, 154, 87, 75)
            caption(2, 378, 11, 76)
            caption(3, 476, 57, 87)
            caption(4, 381, 87, 74)
            return 119
        case 5: // Analysis with and without an AI draft
            require(names.count == 6, "Check system model")
            let xs: [CGFloat] = [46, 232, 418]
            let fills = [pale, pale, teal, light, teal, ink]
            for (i, name) in names.enumerated() {
                node(name, xs[i%3], y+(i < 3 ? 0 : 79), 148, fills[i], 39, 11)
            }
            for yy in [y+19.5, y+98.5] {
                wire([(194,yy), (227,yy)])
                wire([(380,yy), (413,yy)])
            }
            wire([(492,y+39), (492,y+59), (120,y+59), (120,y+75)])
            wire([(306,y+59), (306,y+75)])
            if drawing {
                ctx.setFillColor(teal.cgColor)
                ctx.fillEllipse(in: CGRect(x: 303.8, y: 792-y-61.2, width: 4.4, height: 4.4))
            }
            return 118
        case 8: // Logical schema
            let relations = block.split(separator: "\n").dropFirst(2).dropLast().map { $0.split(separator: " ") }
            let nodes = [("UNIT",46,0), ("INSPECTION",248,0), ("SNAPSHOT",450,0), ("RULE",46,61),
                         ("RESULT",248,61), ("DECISION",248,122), ("REVIEW",450,122)]
            for (label, x, dy) in nodes {
                require(block.contains(label), "Missing schema node: \(label)")
                let fill = label == "RESULT" ? teal : (label == "DECISION" ? ink : pale)
                node(label, CGFloat(x), y+CGFloat(dy), 116, fill, 25, 9.6)
            }
            wire([(162,y+12.5), (244,y+12.5)])
            wire([(450,y+12.5), (368,y+12.5)])
            wire([(508,y+25), (508,y+73.5), (368,y+73.5)])
            wire([(162,y+73.5), (244,y+73.5)])
            wire([(265,y+86), (265,y+118)])
            wire([(364,y+134.5), (446,y+134.5)])
            wire([(347,y+86), (347,y+104), (508,y+104), (508,y+118)])
            let captions: [(CGFloat, CGFloat, CGFloat)] = [
                (164,-1,78), (368,-1,78), (379,59,91), (164,59,78), (270,97,59), (369,120,76), (380,90,94)
            ]
            require(relations.count == captions.count, "Check schema relationships")
            for (i, pt) in captions.enumerated() {
                text(String(relations[i].last!), pt.0, y+pt.1, pt.2, 9, 11, teal, regular, 0, .center)
            }
            return 147
        case 10: // Build and release
            require(names.count == 5 && edges.count == 5, "Check build diagram")
            node(names[0], 46, y+20, 103, pale, 31, 10.3)
            node(names[1], 168, y+20, 95, light)
            node(names[2], 282, y+20, 100, teal)
            node(names[3], 442, y, 124, light, 31, 10.1)
            node(names[4], 442, y+40, 124, pale, 31, 10.1)
            wire([(149,y+35.5), (165,y+35.5)])
            wire([(263,y+35.5), (279,y+35.5)])
            wire([(382,y+35.5), (397,y+35.5), (397,y+15.5), (439,y+15.5)])
            wire([(397,y+35.5), (397,y+55.5), (439,y+55.5)])
            caption(0, 398, 1, 37)
            caption(1, 398, 41, 37)
            return 71
        case 12: // Production configuration
            require(names.count == 5, "Check production diagram")
            for i in names.indices {
                let x = 46 + CGFloat(i)*108
                node(names[i], x, y, 88, [pale, light, light, teal, ink][i], 42, 10.4)
                if i < 4 { wire([(x+88,y+21), (x+105,y+21)]) }
            }
            return 42
        default:
            fatalError("Unexpected diagram on page \(p+1)")
        }
    }
}
