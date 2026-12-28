import AppKit

/// The export card and the project under it (spec §11 #832 (b)). An agent can edit while the card
/// is up, and while the save panel after it is, so the range, the Size rows, the Dynamic Range row
/// and the settings are read again at every change. The save panel's closure keeps the card, which
/// goes on following: the file is made by the settings of the project it is made from.
extension ExportSheetController {

    /// From `loadView`: every change of the project, its range or its open nest.
    func followProject() {
        NotificationCenter.default.addObserver(
            self, selector: #selector(projectChanged(_:)), name: .projectDocumentDidChange,
            object: editor?.document)
    }

    @objc private func projectChanged(_ note: Notification) {
        guard editor?.document != nil else { return }
        let ranged = rangePopup.indexOfSelectedItem == 1
        readRange()
        syncRangePopup()
        if ranged, range == nil {
            rangePopup.selectItem(at: 0)
            rangeLost = true
        }
        followSizes()
        followDynamicRange()
        resolveCard()
    }

    /// The Size rows, listed again only when they differ, the chosen one kept while it is there.
    /// A custom size is left as it is typed.
    private func followSizes() {
        guard let project = editor?.document?.project, let preset = currentPreset else { return }
        let now = try? ReelExport.sizes(project, preset: preset.id)
        guard now == nil || sizesError != nil || now != sizes else { return }
        let (custom, choice) = (isCustomSize && sizesError == nil, currentChoice)
        rebuildSizes()
        if custom {
            sizePopup.selectItem(at: visibleSizes.count)
        } else if choice.sizeRow != nil {
            applySize(choice)
        }
    }

    /// The Dynamic Range row, there only in an HLG project.
    private func followDynamicRange() {
        if isHLGProject, dynamicRangeRow == nil, let grid = formatPopup.superview as? NSGridView {
            configureDynamicRange()
            dynamicRangeRow = grid.insertRow(
                at: 2, with: [fieldLabel("Dynamic Range:"), dynamicRangePopup])
        }
        dynamicRangeRow?.isHidden = !isHLGProject
    }

    /// The settings the save panel's answer is written with, or nil once the inspector's foot has
    /// said why there are none.
    func settingsToWrite() -> ExportSettings? {
        let reason: String
        if rangeLost {
            reason = "the in/out range was cleared while the save panel was open, so nothing was "
                + "exported. Choose Export again."
        } else if editor?.document?.project.duration == 0 {
            reason = "the timeline was emptied while the save panel was open, so nothing was "
                + "exported."
        } else if let settings = resolved {
            guard let refusal = writeRefusal(for: settings) else { return settings }
            reason = refusal
        } else {
            reason = resolveError ?? "these settings are not available any more."
        }
        editor?.document?.refuse("export", reason)
        return nil
    }
}
