import AppKit

/// The public documentation site's address, which Help ▸ Frame Job Help opens
/// (spec §11 PUB-14). `docs_site_proof.py` D14 holds it to the site's own
/// config and the README's links.
enum HelpSite {
    static let url = "https://framejob.boppallewyn.com/"
}

/// Help ▸ Frame Job Help's action, on the delegate like
/// `showGraphicsReference`, so it resolves with no document open.
///
/// **The selector is not `showHelp:`**: `NSApplication` implements that one
/// and comes before its delegate in the responder chain, so a delegate method
/// of that name would never run.
///
/// No MCP mirror: it edits nothing.
extension AppDelegate {
    @objc func showHelpSite(_ sender: Any?) {
        if let url = URL(string: HelpSite.url) { NSWorkspace.shared.open(url) }
    }
}
