import CoreText
import Foundation

// usage: coretext_shape <font.ttf> <postscript-name> <text>
let args = CommandLine.arguments
guard args.count >= 4 else {
    print("usage: coretext_shape <font.ttf> <postscript-name> <text>")
    exit(2)
}
let fontURL = URL(fileURLWithPath: args[1])
var cfErr: Unmanaged<CFError>?
let registered = CTFontManagerRegisterFontsForURL(fontURL as CFURL, .process, &cfErr)
if !registered {
    print("register failed: \(cfErr?.takeRetainedValue() as Any)")
    exit(1)
}
let fontName = args[2] as CFString
let font = CTFontCreateWithName(fontName, 16, nil)
let text = args[3] as NSString
let attr = NSAttributedString(
    string: text as String,
    attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font]
)
let line = CTLineCreateWithAttributedString(attr as CFAttributedString)
let runs = CTLineGetGlyphRuns(line) as NSArray
var ids: [String] = []
for case let run as CTRun in runs {
    var glyphs = [CGGlyph](repeating: 0, count: CTRunGetGlyphCount(run))
    CTRunGetGlyphs(run, CFRange(location: 0, length: 0), &glyphs)
    ids.append(contentsOf: glyphs.map { String($0) })
}
print(ids.joined(separator: " "))
