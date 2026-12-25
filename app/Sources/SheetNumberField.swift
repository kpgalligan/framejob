import AppKit

/// The number field of every sheet (spec §11 #746, #728, #729): a value kept
/// apart from the text it is shown as.
///
/// **Pitfall:** never read one through `doubleValue`, `integerValue` or, while
/// it is being typed in, `stringValue`. AppKit runs the formatter over the text
/// first: a text it refuses answers the typed number once and is emptied, so
/// the next read is 0, and a text it takes is rewritten, so "1." loses its
/// point under the person's hands. `value` reads the text itself and changes
/// nothing.
///
/// The owner sets itself as the delegate and calls `settle()` from
/// `controlTextDidEndEditing`.
final class SheetNumberField: NSTextField {
    private var range: ClosedRange<Double> = 0...0
    /// Reads and writes the Mac's own number format. **Never the field's
    /// `formatter`:** AppKit would run it over the text (above).
    private let numbers = NumberFormatter()
    private var units: [String] = []
    private var holds = false
    private var allowsBlank = false
    /// The value last set or settled on, with every decimal it has.
    private var exact: Double = 0
    /// The text `exact` was shown as.
    private var shown = ""

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("SheetNumberField does not support NSCoder")
    }

    /// Styles the field and gives it its range. `decimals` is what it shows, and
    /// a typed number is rounded to it, so what the field shows is what is used.
    /// `units` may be typed with the number; no other word may, since "50%" is
    /// no rate and "300ms" is not 300 s.
    ///
    /// `holds` keeps a number outside the range in the field, which then cannot
    /// be left, and the sheet's button beeps (`endSheetFieldEditing()`). Without
    /// it `settle()` pulls the number to the nearest end. `allowsBlank` lets the
    /// field be left empty, where the owner says what that means (`isBlank`).
    func configure(
        range: ClosedRange<Double>, decimals: Int, value: Double, units: [String],
        width: CGFloat = 64, delegate: NSTextFieldDelegate, holds: Bool = false,
        grouped: Bool = true, allowsBlank: Bool = false
    ) {
        self.range = range
        self.units = units
        self.holds = holds
        self.allowsBlank = allowsBlank
        numbers.numberStyle = .decimal
        numbers.usesGroupingSeparator = grouped
        numbers.minimumFractionDigits = 0
        numbers.maximumFractionDigits = decimals
        self.delegate = delegate
        alignment = .right
        widthAnchor.constraint(equalToConstant: width).isActive = true
        DSField.style(self)
        self.value = value
    }

    /// The text as it stands, half-typed or not.
    private var text: String { currentEditor()?.string ?? stringValue }

    /// Whether the field is empty, which is no number (Export's Custom fields).
    var isBlank: Bool { text.trimmingCharacters(in: .whitespaces).isEmpty }

    /// The number the field describes, inside its range: exactly the value it
    /// was given while its text is still the one that value was shown as, else
    /// what is typed. A text that is no number leaves the last value standing.
    var value: Double {
        get {
            let text = self.text
            let number = text == shown ? exact : typed(text) ?? exact
            return min(max(number, range.lowerBound), range.upperBound)
        }
        set {
            exact = newValue
            shown = numbers.string(from: NSNumber(value: newValue)) ?? ""
            stringValue = shown
        }
    }

    /// The number `text` says, to the field's decimals; nil when it says none,
    /// or could say two.
    private func typed(_ text: String) -> Double? {
        guard let number = read(bare(text)), number.isFinite else { return nil }
        // A field of whole numbers takes no fraction, rather than dropping it.
        if numbers.maximumFractionDigits == 0 { return number.rounded() == number ? number : nil }
        return numbers.string(from: NSNumber(value: number))
            .flatMap { numbers.number(from: $0)?.doubleValue } ?? number
    }

    /// `text` without the spaces round it, one of the field's own units at either
    /// end, and with a typographic minus made a plain one.
    private func bare(_ text: String) -> String {
        var text = text.replacingOccurrences(of: "−", with: "-")
            .trimmingCharacters(in: .whitespaces)
        for unit in units {
            let end = text.range(of: unit, options: [.caseInsensitive, .anchored, .backwards])
            guard let found = end ?? text.range(of: unit, options: [.caseInsensitive, .anchored])
            else { continue }
            text.removeSubrange(found)
            break
        }
        return text.trimmingCharacters(in: .whitespaces)
    }

    /// The Mac's own number format, or a point or a comma as the decimal mark.
    ///
    /// **"1,500" is fifteen hundred to one person and one and a half to another.**
    /// A thousands mark is read as one only where the field would write the
    /// number that way itself and it is in range ("1,000", ×1000's own text);
    /// one mark before exactly three digits is refused otherwise, unless the
    /// digits before it are a lone 0, which no thousands follow.
    private func read(_ text: String) -> Double? {
        let native = numbers.number(from: text)?.doubleValue
        guard let mark = text.firstIndex(where: { $0 == "." || $0 == "," }) else { return native }
        if String(text[mark]) == numbers.decimalSeparator { return native }
        if let native, numbers.string(from: NSNumber(value: native)) == text {
            return range.contains(native) ? native : nil
        }
        let whole = text[..<mark].drop { $0 == "-" || $0 == "+" }
        let fraction = text[text.index(after: mark)...]
        let digits = "0123456789"
        guard whole.allSatisfy(digits.contains), fraction.allSatisfy(digits.contains),
            fraction.count != 3 || whole == "0" || whole.isEmpty
        else { return nil }
        return Double(text.replacingOccurrences(of: ",", with: "."))
    }

    /// Text that says no number keeps the focus, as AppKit's own formatters do,
    /// so a button (`endSheetFieldEditing()`) beeps rather than going ahead
    /// with a number that is not on screen. So does one out of range that the
    /// field `holds`.
    override func textShouldEndEditing(_ textObject: NSText) -> Bool {
        let text = textObject.string
        let taken: Bool
        if isBlank {
            taken = allowsBlank
        } else if text == shown {
            taken = true
        } else if let number = typed(text) {
            taken = !holds || range.contains(number)
        } else {
            taken = false
        }
        return taken && super.textShouldEndEditing(textObject)
    }

    /// Takes what was typed and shows it as it was taken; an empty field stays
    /// empty.
    func settle() {
        guard !isBlank else { return }
        value = value
    }
}
