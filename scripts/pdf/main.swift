import AppKit
import PDFKit

for face in [regular, bold, serif] {
    require(NSFont(name: face, size: 11) != nil, "Missing font: \(face). Check Font Book on this Mac.")
}

let templates: [(id: String, md: String, pdf: String, count: Int, layout: Report.Type)] = [
    ("summary", "business/executive-summary.md", "business/ThroughLine-Executive-Summary.pdf", 1, Guide.self),
    ("product", "business/product-overview.md", "business/ThroughLine-Company-Overview.pdf", 2, Guide.self),
    ("review", "business/blind-spot-review.md", "business/ThroughLine-Blind-Spot-Review.pdf", 1, Infographic.self),
    ("consulting", "business/consulting-firms.md", "business/ThroughLine-Consulting-Firms.pdf", 1, Guide.self),
    ("kickoff", "business/kickoff-page-sample.md", "business/ThroughLine-Kickoff-Page-Sample.pdf", 1, Sample.self),
    ("analyst", "business/analyst-guide.md", "business/ThroughLine-Analyst-Guide.pdf", 2, Guide.self),
    ("security", "business/it-security.md", "business/ThroughLine-IT-Security.pdf", 2, Guide.self),
    ("intro", "business/at-a-glance.md", "business/ThroughLine-At-a-Glance.pdf", 1, Introduction.self),
    ("health", "business/family-health-center-worcester.md", "business/ThroughLine-Family-Health-Center-of-Worcester.pdf", 1, HealthCenter.self),
    ("technical", "business/technical-background.md", "business/ThroughLine-Technical-Background.pdf", 12, Technical.self)
]

var args = CommandLine.arguments.dropFirst()
let check = args.first == "--check"
if check { args = args.dropFirst() }
let selected = templates.filter { args.isEmpty || args.contains($0.id) }
require(args.isEmpty || args.count == selected.count,
        "Usage: sh scripts/pdf.sh [--check] [\(templates.map { $0.id }.joined(separator: " "))]")

do {
    let rules = try String(contentsOfFile: "AGENTS.md", encoding: .utf8)
    var updates: [(URL, Data)] = []
    for item in selected {
        try autoreleasepool {
            let report = try item.layout.init(source: item.md)
            let url = URL(fileURLWithPath: item.pdf)
            let data = report.render().dataRepresentation()!
            let built = PDFDocument(data: data)!
            verify(built, report, item.count, rules)
            if matches(PDFDocument(url: url), built) {
                print("OK  \(item.pdf) (\(item.count) \(item.count == 1 ? "page" : "pages"))")
            } else {
                updates.append((url, data))
            }
        }
    }
    if check && !updates.isEmpty {
        for (url, _) in updates { print("Out of date: \(url.lastPathComponent)") }
        require(false, "Run sh scripts/pdf.sh to regenerate the affected PDFs.")
    }
    for (url, data) in updates {
        try data.write(to: url, options: .atomic)
        print("Updated  \(url.lastPathComponent)")
    }
} catch {
    fputs("PDF: \(error.localizedDescription)\n", stderr)
    exit(1)
}
