import AppKit

#if FRAMEJOB_DEV_TOOLS
/// A demo step's key press (spec §11 FV-2): a character or a named key, with modifiers,
/// spelled `cmd+shift+z`, on the key the CURRENT layout types it with (DV-16).
struct DemoKey {
    let spelled: String
    let code: CGKeyCode
    let flags: CGEventFlags

    private static let named: [String: CGKeyCode] = [
        "return": 36, "tab": 48, "space": 49, "delete": 51, "esc": 53,
        "left": 123, "right": 124, "down": 125, "up": 126,
    ]
    private static let modifiers: [String: CGEventFlags] = [
        "cmd": .maskCommand, "shift": .maskShift, "opt": .maskAlternate, "ctrl": .maskControl,
    ]

    static func parse(_ text: String, step: Int) throws -> DemoKey {
        let tokens = text.lowercased().split(separator: "+").map(String.init)
        guard let last = tokens.last, !last.isEmpty else {
            throw DemoDriverError(message: "Step \(step): keys is spelled like cmd+shift+z.")
        }
        var flags: CGEventFlags = []
        for token in tokens.dropLast() {
            guard let flag = modifiers[token] else {
                throw DemoDriverError(
                    message: "Step \(step): \(token) is not a modifier (cmd, shift, opt, ctrl).")
            }
            flags.insert(flag)
        }
        guard let code = named[last] ?? code(for: last) else {
            throw DemoDriverError(message: "Step \(step): no key on this layout types \(last).")
        }
        return DemoKey(spelled: tokens.joined(separator: "+"), code: code, flags: flags)
    }

    /// One typed character as a key press on the CURRENT layout: the key that types it
    /// unshifted, else shifted, with the character itself as the event's text, so a field
    /// receives exactly what the script spelled. Return and other control characters are
    /// refused: Return in a sheet's field presses the sheet's default button (DV-15).
    static func typing(_ character: Character, step: Int) throws -> DemoKey {
        let text = String(character)
        guard let source = CGEventSource(stateID: .privateState),
              !character.isNewline, character.unicodeScalars.allSatisfy({ $0.value >= 0x20 })
        else {
            throw DemoDriverError(message: "Step \(step): type takes printable text; no Return, "
                + "tab or control character.")
        }
        for flags in [CGEventFlags(), .maskShift] {
            for code in CGKeyCode(0)..<CGKeyCode(128) {
                guard let cg = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: true)
                else { continue }
                cg.flags = flags
                // A modifier key's code (54-63) makes a flagsChanged event, whose `characters`
                // raises: Doctored's "D9822B" searched past them unshifted and crashed (DV-20).
                guard let event = NSEvent(cgEvent: cg), event.type == .keyDown else { continue }
                if event.characters == text {
                    return DemoKey(spelled: text, code: code, flags: flags)
                }
            }
        }
        throw DemoDriverError(message: "Step \(step): no key on this layout types \(text).")
    }

    /// The virtual key the CURRENT layout translates to `character` unshifted: a script names
    /// the character, never a US-layout code.
    private static func code(for character: String) -> CGKeyCode? {
        guard character.count == 1, let source = CGEventSource(stateID: .privateState) else {
            return nil
        }
        for code in CGKeyCode(0)..<CGKeyCode(128) {
            guard let cg = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: true),
                  let event = NSEvent(cgEvent: cg), event.type == .keyDown
            else { continue }
            if event.charactersIgnoringModifiers?.lowercased() == character { return code }
        }
        return nil
    }
}
#endif
