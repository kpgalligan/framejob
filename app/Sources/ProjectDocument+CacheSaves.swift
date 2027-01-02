import AppKit

/// Every save of the package announced to the cache ledger, so no marker,
/// waveform or voice file lands between the save's listing and its swap
/// (`MediaImporter.CacheLedger`, `MediaCacheLedger.swift`).
///
/// This one override is enough: ⌘S, Save As, autosave and `save_project`
/// all funnel through `save(to:ofType:for:completionHandler:)`, and NSDocument
/// lists the package for its lazy `cache/` wrapper and swaps the new package
/// in before that completion runs. `saveBegan` waits for a publication
/// already being written; `saveEnded` runs before the caller's handler.
///
/// `-RCDevSaveHold <s>` (dev tools only, spec §11 #429) holds each save on
/// the main thread for s seconds after the new package has been written and
/// before NSDocument swaps it in, inside `saveBegan` … `saveEnded`: the
/// window in which a cache file written outside the ledger goes with the old
/// package. A proof publishes during it (`analysis_proof.py` A14,
/// `save_hold_proof.py`), and the hold's start releases a cache writer held
/// at its gate (`CacheLedgerDev`, spec §11 #552).
extension ProjectDocument {
    #if FRAMEJOB_DEV_TOOLS
    static let devSaveHoldKey = "RCDevSaveHold"
    #endif

    /// The package, then a clone of the document's own footage unless this is a save in place
    /// (`+OwnMedia`, spec §11 #743 (c)), then the dev tools' hold.
    override func write(
        to url: URL, ofType typeName: String, for saveOperation: NSDocument.SaveOperationType,
        originalContentsURL absoluteOriginalContentsURL: URL?
    ) throws {
        clonesOwnMedia = Self.clonesOwnMedia(for: saveOperation)
        defer { clonesOwnMedia = false }
        try super.write(
            to: url, ofType: typeName, for: saveOperation,
            originalContentsURL: absoluteOriginalContentsURL)
        if clonesOwnMedia { try cloneOwnMedia(into: url) }
        #if FRAMEJOB_DEV_TOOLS
        let seconds = UserDefaults.standard.double(forKey: Self.devSaveHoldKey)
        guard seconds > 0 else { return }
        // The hold, told to the ledger's gates (spec §11 #552).
        let directory = intendedCacheDirectory
        if let directory { CacheLedgerDev.shared.saveHold(true, in: directory) }
        Thread.sleep(forTimeInterval: seconds)
        if let directory { CacheLedgerDev.shared.saveHold(false, in: directory) }
        #endif
    }

    override func save(
        to url: URL, ofType typeName: String, for saveOperation: NSDocument.SaveOperationType,
        completionHandler: @escaping ((any Error)?) -> Void
    ) {
        if let fileURL, isSaveOntoItself(saveOperation, url) {
            return save(
                to: fileURL, ofType: typeName, for: .saveOperation,
                completionHandler: completionHandler)
        }
        if saveOperation == .saveAsOperation {
            do { try requireFootageKept(savingTo: url) } catch { return completionHandler(error) }
        }
        guard let directory = intendedCacheDirectory else {
            super.save(to: url, ofType: typeName, for: saveOperation) { error in
                if error == nil { self.ownGraphics(in: url) }
                completionHandler(error)
            }
            return
        }
        let save = MediaImporter.CacheLedger.shared.saveBegan(cacheDir: directory)
        super.save(to: url, ofType: typeName, for: saveOperation) { error in
            MediaImporter.CacheLedger.shared.saveEnded(cacheDir: directory, save: save)
            if error == nil { self.ownGraphics(in: url) }
            completionHandler(error)
        }
    }

    /// The package at `url`, just put in place, given graphics and filter files of its own (spec
    /// §11 #831, WF-21 (c)). Replacing the graphics wakes the store's watch, which opens each by
    /// path again.
    private func ownGraphics(in url: URL) {
        SavedFileLock.unshare(
            url.appendingPathComponent(Self.graphicsDirectoryName, isDirectory: true))
        let filters = url.appendingPathComponent(Self.filtersDirectoryName, isDirectory: true)
        SavedFileLock.unshare(filters)
    }
}
