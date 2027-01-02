import AppKit

// A written filter's compile that ended, in the preview (spec §11 WF-29 (b)). The preview never
// waits: a clip is drawn without a filter still compiling. A playing preview draws it at its next
// frame by itself; a paused one is composed again here, with no edit and no rebuild, since the plan
// did not change. The inspector is read again, since a filter's row says why it is not drawn
// (WF-30 (c)).
extension EditorViewController {
    /// A window whose project has no `filters/` folder composes nothing.
    @objc func filterProgramsDidChange(_ note: Notification) {
        guard let document = document,
            ReverseSource.shared.resolution(for: document.recipeKey).filters != nil
        else { return }
        playback.refreshPausedFrame()
        inspector?.refresh(isLive: false)
    }
}
