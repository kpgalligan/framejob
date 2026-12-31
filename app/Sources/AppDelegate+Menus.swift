import AppKit

/// The whole menu bar (spec §9): `buildMainMenu()`, the eight menus it hangs off
/// it (the ninth, Insert, is `AppDelegate+GraphicMenu.swift`'s, and the
/// tenth, View, with its submenus, is `AppDelegate+ViewMenu.swift`'s, a
/// pure move, creator-jobs CJ0c), the submenus under those but the Clip
/// menu's (`AppDelegate+ClipMenus.swift`'s, a pure move, grading GR1), and the
/// three helpers every row is made with — `item`, `tagged` and `submenuItem`.
///
/// **The seam is the one `AppDelegate.swift`'s own doc already promised.** A
/// menu item here names a **nil-target selector** and nothing else: it is
/// dispatched down the responder chain and validated by whoever implements it,
/// so no line in this file reaches into a document or a view controller. What
/// stays behind in `AppDelegate.swift` is therefore everything with a life of
/// its own — the launch and terminate callbacks, the document plumbing, the
/// agent-server switch, and the handful of `@objc` actions the delegate itself
/// implements for the selectors named here.
///
/// The cut is the size payment `AppDelegate.swift` owed at 625 lines against
/// app/CLAUDE.md's ~600 cap, taken BEFORE the View menu grew phase 8's Preview
/// Quality submenu and Preview Window item — which it now has, and which is the
/// order `ExportSheetOptions.swift` and `ExporterSettings.swift` were both
/// taken in.
/// It is a pure move: the same declarations, in the same order, with the same
/// bodies.
///
/// **The toll is visibility**. `private` on an extension member reaches only
/// its own file, so `buildMainMenu()` is internal now —
/// `applicationWillFinishLaunching` calls it from the other half — and so are
/// `item` and `submenuItem`, which `AppDelegate+GraphicMenu.swift` builds the
/// Insert menu with (road map 10's G5b), and `tagged`, which
/// `AppDelegate+ClipMenus.swift`'s builders use (grading GR1), as `clipMenu()`
/// here calls theirs, and `AppDelegate+ViewMenu.swift`'s `viewMenu()` is
/// internal there because `buildMainMenu()` here calls it (creator-jobs CJ0c).
/// The other builders and helpers stay
/// `private`, because Swift's `private` covers a type's extensions within one
/// file and each is called only from inside this one. Nothing needed to
/// become a stored property either, which is what makes an extension a legal
/// home for it: the menu bar is built out
/// of selectors, `TransitionKind.allCases` and `ClipLabel.allCases`, and holds
/// no state at all once it is hung off `NSApp`.
extension AppDelegate {

    /// The menu bar itself, hung off `NSApp` in
    /// `applicationWillFinishLaunching`. Internal rather than private for
    /// exactly that reason and no other: its one caller is the lifecycle half
    /// of the class, in `AppDelegate.swift`.
    func buildMainMenu() -> NSMenu {
        let mainMenu = NSMenu(title: "MainMenu")
        mainMenu.addItem(submenuItem(appMenu()))
        mainMenu.addItem(submenuItem(fileMenu()))
        mainMenu.addItem(submenuItem(editMenu()))
        mainMenu.addItem(submenuItem(insertMenu()))
        mainMenu.addItem(submenuItem(clipMenu()))
        mainMenu.addItem(submenuItem(trackMenu()))
        mainMenu.addItem(submenuItem(markMenu()))
        mainMenu.addItem(submenuItem(viewMenu()))

        let windowMenu = self.windowMenu()
        mainMenu.addItem(submenuItem(windowMenu))
        NSApp.windowsMenu = windowMenu

        let helpMenu = self.helpMenu()
        mainMenu.addItem(submenuItem(helpMenu))
        NSApp.helpMenu = helpMenu

        return mainMenu
    }

    func submenuItem(_ menu: NSMenu) -> NSMenuItem {
        let item = NSMenuItem(title: menu.title, action: nil, keyEquivalent: "")
        item.submenu = menu
        return item
    }

    func item(
        _ title: String,
        _ action: Selector?,
        _ key: String = "",
        _ modifiers: NSEvent.ModifierFlags = [.command]
    ) -> NSMenuItem {
        let item = NSMenuItem(title: title, action: action, keyEquivalent: key)
        if !key.isEmpty {
            item.keyEquivalentModifierMask = modifiers
        }
        return item
    }

    /// A tagged item — the idiom for a menu built from an enum's cases, so
    /// the menu and the enum can never drift apart.
    func tagged(_ title: String, _ action: Selector?, _ tag: Int) -> NSMenuItem {
        let item = NSMenuItem(title: title, action: action, keyEquivalent: "")
        item.tag = tag
        return item
    }

    private func appMenu() -> NSMenu {
        let menu = NSMenu(title: "Frame Job")
        menu.addItem(item("About Frame Job", #selector(AppDelegate.showAboutPanel(_:))))
        #if FRAMEJOB_UPDATER
        // Sparkle, in the published build only (spec §11 PUB-7);
        // AppDelegate+Updates.swift implements it.
        menu.addItem(item("Check for Updates…", #selector(AppDelegate.checkForUpdates(_:))))
        #endif
        menu.addItem(.separator())
        // Road map 6 §5d: the app's first window for something PERSISTED,
        // in the place macOS puts one. ⌘, is unclaimed by spec §9's table —
        // the nudge pair is the BARE `,` and `.`.
        menu.addItem(item("Settings…", #selector(AppDelegate.showSettings(_:)), ","))
        menu.addItem(.separator())
        menu.addItem(item("Hide Frame Job", #selector(NSApplication.hide(_:)), "h"))
        menu.addItem(
            item(
                "Hide Others", #selector(NSApplication.hideOtherApplications(_:)), "h",
                [.command, .option]))
        menu.addItem(item("Show All", #selector(NSApplication.unhideAllApplications(_:))))
        menu.addItem(.separator())
        menu.addItem(item("Quit Frame Job", #selector(NSApplication.terminate(_:)), "q"))
        return menu
    }

    private func fileMenu() -> NSMenu {
        let menu = NSMenu(title: "File")
        menu.addItem(item("New Project", #selector(newProject(_:)), "n"))
        // Directly under New Project with no separator, because both make a
        // document out of nothing (road map 3 §4). ⌥⌘N: ⌘N and ⇧⌘N are
        // taken, and the modifier keeps the key off the first responder. It
        // reads "Stop Recording" while one runs — `AppDelegate.validateMenuItem`
        // retitles it, the agent-server item's precedent.
        menu.addItem(
            item(
                "New Recording…", #selector(AppDelegate.newRecording(_:)), "n",
                [.command, .option]))
        // Retitled Resume Recording and enabled only while a recording runs
        // (`validateMenuItem`); no key (#98).
        menu.addItem(item("Pause Recording", #selector(AppDelegate.pauseOrResumeRecording(_:))))
        // The In–Out range as a new untitled project (spec §11 CJ-52); no key.
        menu.addItem(
            item(
                "New Project from Range…",
                #selector(EditorViewController.newProjectFromRange(_:))))
        // The timeline's 9:16, 4:5 or 1:1 version, opened as a copy or made in place (spec §11
        // VR-39); no key.
        menu.addItem(
            item(
                "Make Vertical Version…",
                #selector(EditorViewController.showVerticalVersionSheet(_:))))
        menu.addItem(item("Open…", #selector(NSDocumentController.openDocument(_:)), "o"))

        // AppKit auto-populates a submenu whose sole item's action is
        // clearRecentDocuments: as the Open Recent menu.
        let openRecent = NSMenu(title: "Open Recent")
        openRecent.addItem(
            item("Clear Menu", #selector(NSDocumentController.clearRecentDocuments(_:))))
        let openRecentItem = NSMenuItem(title: "Open Recent", action: nil, keyEquivalent: "")
        openRecentItem.submenu = openRecent
        menu.addItem(openRecentItem)

        menu.addItem(.separator())
        menu.addItem(item("Close", #selector(NSWindow.performClose(_:)), "w"))
        menu.addItem(item("Save", #selector(NSDocument.save(_:)), "s"))
        menu.addItem(item("Save As…", #selector(NSDocument.saveAs(_:)), "s", [.command, .shift]))
        menu.addItem(item("Revert to Saved", #selector(NSDocument.revertToSaved(_:))))
        menu.addItem(.separator())
        menu.addItem(
            item(
                "Add Media…", #selector(EditorViewController.addMediaFiles(_:)), "i",
                [.command, .shift]))
        // The three caption items sit together, in the order a caption track
        // comes into being and leaves again: read one in, make one from
        // speech, write one back out. None of the three takes a key
        // equivalent — spec §9's "proposed, not yet bound" table claims no
        // row for phase 4, and a modifier-less menu key would be resolved
        // ahead of the first responder and steal a letter the editor's own
        // `keyDown` owns (the reason recorded at Remove Silences… below).
        menu.addItem(
            item("Import Captions…", #selector(EditorViewController.importCaptions(_:))))
        menu.addItem(
            item("Generate Captions…", #selector(EditorViewController.generateCaptions(_:))))
        menu.addItem(
            item("Export Captions…", #selector(EditorViewController.exportCaptions(_:))))
        // Road map creator-jobs VR4a (spec §11 VR-45): the word caption tracks re-paged on the
        // canvas being edited, one undo step; no key, the caption items' reason above.
        menu.addItem(
            item(
                "Re-lay Captions for This Canvas",
                #selector(EditorViewController.relayCaptions(_:))))
        menu.addItem(
            item("Consolidate Media…", #selector(EditorViewController.consolidateMedia(_:))))
        // Road map 10's G5b: a face or a picture into the package's
        // graphics/, `import_graphic_font`'s and `import_graphic_asset`'s
        // body. No key equivalents, the caption items' reason above.
        menu.addItem(
            item("Add Font to Graphics…", #selector(EditorViewController.addGraphicFont(_:))))
        menu.addItem(
            item("Add Image to Graphics…", #selector(EditorViewController.addGraphicImage(_:))))
        addGraphicFileItems(to: menu)
        menu.addItem(.separator())
        menu.addItem(item("Export…", #selector(EditorViewController.exportProject(_:)), "e"))
        // Save Frame… is the still-image sibling of Export… and sits beside
        // it under the same letter (road map 2's phase 7a): ⌘E writes the
        // movie, ⌥⌘E writes the one frame under the playhead. Spec §9's
        // "proposed, not yet bound" table claimed ⌥⌘E for this phase and the
        // row has been promoted into the bound table above it. The modifier
        // matters: a modifier-less menu key equivalent is resolved ahead of
        // the first responder, which is why the caption items take none, but
        // ⌥⌘ is nobody's bare key.
        menu.addItem(
            item(
                "Save Frame…", #selector(EditorViewController.saveFrame(_:)), "e",
                [.command, .option]))
        return menu
    }

    private func editMenu() -> NSMenu {
        let menu = NSMenu(title: "Edit")
        // NSUndoManager answers these through the responder chain; the
        // document owns the manager, so there is nothing to implement here.
        menu.addItem(item("Undo", Selector(("undo:")), "z"))
        menu.addItem(item("Redo", Selector(("redo:")), "z", [.command, .shift]))
        menu.addItem(.separator())
        menu.addItem(item("Cut", #selector(EditorViewController.cut(_:)), "x"))
        menu.addItem(item("Copy", #selector(EditorViewController.copy(_:)), "c"))
        menu.addItem(item("Paste", #selector(EditorViewController.paste(_:)), "v"))
        menu.addItem(
            item(
                "Paste Attributes", #selector(EditorViewController.pasteAttributes(_:)), "v",
                [.command, .option]))
        menu.addItem(
            item(
                "Paste Graphic Properties",
                #selector(EditorViewController.pasteGraphicProperties(_:))))
        menu.addItem(
            item("Duplicate", #selector(EditorViewController.duplicateClips(_:)), "d"))
        // Bare ⌫: U+0008 (NSBackspaceCharacter) is what AppKit matches the
        // Delete key against and what it draws as ⌫ (U+007F is forward
        // delete, ⌦). A modifier-less key equivalent is resolved ahead of the
        // first responder, so EditorViewController.validateUserInterfaceItem
        // must keep this item disabled unless there is something to delete
        // and no text is being edited — otherwise it swallows every Delete.
        menu.addItem(
            item("Delete", #selector(EditorViewController.deleteClips(_:)), "\u{8}", []))
        menu.addItem(
            item(
                "Ripple Delete", #selector(EditorViewController.rippleDeleteClips(_:)),
                "\u{8}", [.command]))
        menu.addItem(.separator())
        // The two placement edits for the Media tab's selected file. No key
        // equivalent: they are reached often enough from the row's own
        // context menu and from an ⌥ / ⇧⌥ drop, and the letters a cutter
        // expects for them (F and D) are both taken.
        menu.addItem(
            item(
                "Insert at Playhead", #selector(EditorViewController.insertMediaAtPlayhead(_:))))
        menu.addItem(
            item(
                "Overwrite at Playhead",
                #selector(EditorViewController.overwriteMediaAtPlayhead(_:))))
        menu.addItem(.separator())
        menu.addItem(item("Select All", #selector(EditorViewController.selectAll(_:)), "a"))
        menu.addItem(
            item(
                "Select After Playhead", #selector(EditorViewController.selectAfterPlayhead(_:)),
                "a", [.command, .option]))
        menu.addItem(
            item(
                "Select All on Track", #selector(EditorViewController.selectAllClipsOnTrack(_:))))
        menu.addItem(.separator())
        // The Transcript tab's find bar (spec §11 TX-37) while that tab
        // shows, and the Media tab's search field while that tab shows it
        // (TX-45). It mirrors no edit, so it has no agent tool: Find moves
        // only view state.
        menu.addItem(item("Find…", #selector(EditorViewController.findInTranscript(_:)), "f"))
        return menu
    }

    private func clipMenu() -> NSMenu {
        let menu = NSMenu(title: "Clip")
        menu.addItem(item("Split", #selector(EditorViewController.splitAtPlayhead(_:)), "t"))
        // Road map "creator-jobs" CJ2b (spec §11 CJ-29), beside Split: the UI
        // path `split_at_shots` names. No key equivalent, for Normalize's reason.
        menu.addItem(
            item("Split at Shot Changes", #selector(EditorViewController.splitAtShotChanges(_:))))
        // W and E are BARE keys (spec §9), handled in the editor's keyDown so
        // they can never be stolen from a text field the way a modifier-less
        // key equivalent would be.
        menu.addItem(
            item("Trim Start to Playhead", #selector(EditorViewController.trimStartToPlayhead(_:))))
        menu.addItem(
            item("Trim End to Playhead", #selector(EditorViewController.trimEndToPlayhead(_:))))
        menu.addItem(.separator())
        menu.addItem(
            item(
                "Freeze Frame", #selector(EditorViewController.freezeFrame(_:)), "f",
                [.command, .shift]))
        menu.addItem(
            item(
                "Detach Audio", #selector(EditorViewController.detachAudio(_:)), "d",
                [.command, .option]))
        // Detach Audio's way back (spec §11 AU-95, AU-97): its key plus ⇧.
        menu.addItem(
            item(
                "Attach Audio", #selector(EditorViewController.attachAudio(_:)), "d",
                [.command, .option, .shift]))
        // Road map 2's phase 5c, next to Detach Audio because those two are
        // the Clip menu's only sound commands. It duplicates the Audio
        // section's button deliberately (contract D-C8): a command reachable
        // from a pane alone can be lost — Add Shape's lesson — and a menu item
        // is what gives the `normalize_clip` mirror a UI path to name.
        //
        // No key equivalent: spec §9's "proposed, not yet bound" table claims
        // no row for phase 5, and a modifier-less menu key would be resolved
        // ahead of the first responder and steal a letter the editor's own
        // `keyDown` owns (the reason spelled out at Remove Silences… below).
        //
        // The title is the button's title and the string `AgentCatalog`'s
        // `normalize_clip` description names as this command's UI path. Three
        // spellings of one command is how the halves drift.
        menu.addItem(item("Normalize", #selector(EditorViewController.normalizeClips(_:))))
        // Road map "audio" AP6 (spec §11 AU-65), right after Normalize: the
        // UI path `enhance_voice` names. No key equivalent, for Normalize's
        // reason.
        menu.addItem(item("Enhance Voice", #selector(EditorViewController.enhanceVoice(_:))))
        // AP12 (spec §11 AU-121): the UI path `match_audio` names; no key.
        menu.addItem(item("Match Audio…", #selector(EditorViewController.matchAudio(_:))))
        // Road map "audio-sync" AS-1, beside Normalize: the UI path
        // `sync_audio` names. No key equivalent, for Normalize's reason.
        menu.addItem(
            item("Synchronize Audio", #selector(EditorViewController.synchronizeAudio(_:))))
        // Road map "creator-jobs" SW2b (spec §11 SW-26), right after Synchronize Audio, which
        // it needs first: the UI path `switch_by_speaker` names. No key equivalent.
        menu.addItem(
            item(
                "Switch by Speaker…",
                #selector(EditorViewController.showSwitchBySpeakerSheet(_:))))
        menu.addItem(
            item(
                "Add Action", #selector(EditorViewController.addActionAtPlayhead(_:)), "k",
                [.command, .option]))
        // Road map "creator-jobs" CU7 (spec §11 CU-76), right after Add
        // Action: the UI path `auto_zoom` names. No key equivalent.
        menu.addItem(item("Auto Zoom…", #selector(EditorViewController.showAutoZoomSheet(_:))))
        // VR2b2 (spec §11 VR-29 (i)), right after Auto Zoom… (both write moves on the action
        // lane): the UI path `reframe_clip` names, with `replace: true`. No key equivalent.
        menu.addItem(
            item("Follow Subject…", #selector(EditorViewController.showFollowSubjectSheet(_:))))
        // CU8 (spec §11 CU-84), after Auto Zoom… and Follow Subject…: the UI path
        // `add_shortcut_overlays`.
        menu.addItem(
            item("Add Shortcut Overlays", #selector(EditorViewController.addShortcutOverlays(_:))))
        // CU9b (spec §11 CU-93), right after Add Shortcut Overlays: the UI path
        // `speed_up_typing` names. No key equivalent.
        menu.addItem(
            item("Speed Up Typing…", #selector(EditorViewController.showSpeedUpTypingSheet(_:))))
        menu.addItem(item("Speed…", #selector(EditorViewController.showSpeedSheet(_:))))
        // #340 (spec §11 SR-24), right after Speed…: the UI path
        // `add_speed_ramp` names. No key equivalent, for Remove Silences…'
        // reason below.
        menu.addItem(
            item("Speed Ramp…", #selector(EditorViewController.showSpeedRampSheet(_:))))
        menu.addItem(
            item("Close Gap", #selector(EditorViewController.closeGapAtPlayhead(_:))))
        // Road map "creator-jobs" CU9a (spec §11 CU-90 (d)), right after Close
        // Gap: the UI path `retime_range` names. No key equivalent, for
        // Remove Silences…' reason below.
        menu.addItem(
            item("Retime Range…", #selector(EditorViewController.showRetimeSheet(_:))))
        // Road map 2's phase 3a — a cutting command, so it sits with Close Gap
        // rather than in the identity group below the separator. No key
        // equivalent, deliberately: every bare letter belongs to the editor's
        // own `keyDown` (spec §9), and a modifier-less menu key would be
        // resolved ahead of the first responder and steal it back.
        menu.addItem(
            item("Remove Silences…", #selector(EditorViewController.removeSilences(_:))))
        // Road map "cut-by-transcript" CT-3 (spec §11 TR-10), right after
        // Remove Silences…: the UI path `detect_fillers` and
        // `transcribe_for_fillers` name. No key equivalent, for Remove
        // Silences…' reason above.
        menu.addItem(
            item("Remove Filler Words…", #selector(EditorViewController.removeFillerWords(_:))))
        menu.addItem(submenuItem(transitionMenu()))
        // Road map 5's E2, beside Transition ▸: the two "how the clip arrives"
        // submenus together (a recorded deviation from §5f's "after Label").
        // No key equivalent, for Remove Silences…' reason above.
        menu.addItem(submenuItem(motionMenu()))
        // Grading's GR5b (spec §11 GR-7): Look ▸ right after Motion ▸, the menu
        // half of the Color sub-tab's Look section. No key equivalent, for
        // Remove Silences…' reason above.
        menu.addItem(submenuItem(lookMenu()))
        // #390 (spec §11 AU-158): Voice ▸ right after Look ▸, the menu half of
        // the Sound tab's Voice Effect section and a UI path `set_audio`'s
        // `voice` names. No key equivalent, for Remove Silences…' reason above.
        menu.addItem(submenuItem(voiceMenu()))
        // Road map "creator-jobs" CO3 (spec §11 CO-30 (e)), right after Look ▸:
        // the UI path `set_video`'s `cutout` and `analyze_cutout` name. No key
        // equivalent (the owner's answer, 2026-11-01).
        menu.addItem(
            item("Remove Background", #selector(EditorViewController.toggleRemoveBackground(_:))))
        // Road map "stage-3d" ST2 and ST7 (spec §11 ST-15): right after Remove Background, the UI
        // paths `set_video`'s `stage` and `add_camera_action` name. No key equivalents (bare Z is
        // Zoom to Region).
        menu.addItem(item("Film in 3D", #selector(EditorViewController.toggleFilmIn3D(_:))))
        menu.addItem(item("Aim 3D Camera", #selector(EditorViewController.aimStageCamera(_:))))
        // Road map "creator-jobs" CO6 (spec §11 CO-66): Camera Layout ▸ right after Remove
        // Background, the UI path `switch_layout` names. No key equivalent.
        menu.addItem(submenuItem(cameraLayoutMenu()))
        // SW1 (spec §11 SW-15): Switch Angle ▸ right after Camera Layout ▸, filled on
        // open, the UI path `switch_angle` names. No key equivalent.
        menu.addItem(submenuItem(switchAngleMenu()))
        menu.addItem(.separator())
        // Road map 2's phase 6c — what goes BEHIND the picture, in a group of
        // its own because neither item edits the selection: both put a clip on
        // a new back-most track (`core/src/edit_background.rs`).
        //
        // Add Background is a SUBMENU rather than one dialog. Its two rows are
        // two different commands, not two settings of one: Solid Color takes
        // no dialog at all — hence no ellipsis — because the plate is
        // re-coloured in the Clip tab's Fill row afterwards, which is also how
        // a full-canvas gradient is reached, while Image… is an open panel.
        //
        // Neither takes a key equivalent, and neither claims a row in spec
        // §9's "proposed, not yet bound" table: every bare letter belongs to
        // the editor's own `keyDown`, and a modifier-less menu key would be
        // resolved ahead of the first responder and steal it back (the reason
        // recorded at Remove Silences… above).
        menu.addItem(submenuItem(backgroundMenu()))
        menu.addItem(
            item(
                "Add Blurred Background",
                #selector(EditorViewController.addBlurredBackground(_:))))
        menu.addItem(.separator())
        // Identity (format version 3): the clip's own name and its label.
        menu.addItem(
            item(
                "Rename…", #selector(EditorViewController.renameClip(_:)), "r",
                [.command, .shift]))
        menu.addItem(submenuItem(labelMenu()))
        menu.addItem(.separator())
        menu.addItem(item("Nest", #selector(EditorViewController.nestClips(_:)), "g"))
        menu.addItem(
            item("Un-nest", #selector(EditorViewController.unnestClips(_:)), "g", [.command, .shift]))
        // Road map 2's phase 9, in the grouping group because going inside a
        // nest is the third thing you do with one. ⌘↓ and ⌘↑ are the pair
        // spec §9's "proposed, not yet bound" table claimed for this phase
        // and the row has been promoted into the bound table above it.
        //
        // **A modifier does not keep a menu key equivalent out of the first
        // responder's way**, and this comment claimed it did until the phase
        // was read back. `NSApplication.sendEvent` offers every main-menu
        // equivalent the key-down BEFORE the window dispatches it, modifier
        // or none; what the modifier changes is only WHICH of the field
        // editor's bindings is displaced — here `moveToBeginningOfDocument:`
        // and `moveToEndOfDocument:`. So this pair is validated DEAD while
        // text is being edited, the bare ⌫ above's rule exactly
        // (`EditorViewController+NestScope.swift`'s
        // `validateNestScopeAction`). What a modifier-less letter would cost
        // on top of that is the editor's own `keyDown` map, which owns every
        // bare key (spec §9) and is the reason phases 4, 5 and 6 took no key
        // equivalent at all.
        //
        // Two items rather than one toggle, unlike View ▸ Preview Window: in
        // and out are different distances — ⌘↑ comes out ONE level of a stack
        // that can be eight deep — so a single checkmarked row could not say
        // what it would do.
        menu.addItem(
            item("Open Nest", #selector(EditorViewController.openNest(_:)), "\u{F701}", [.command]))
        menu.addItem(
            item("Close Nest", #selector(EditorViewController.closeNest(_:)), "\u{F700}", [.command]))
        return menu
    }

    private func trackMenu() -> NSMenu {
        let menu = NSMenu(title: "Track")
        menu.addItem(
            item("New Track", #selector(EditorViewController.newTrack(_:)), "n", [.command, .shift]))
        menu.addItem(item("Remove Track", #selector(EditorViewController.removeTrack(_:))))
        menu.addItem(
            item("Remove Empty Tracks", #selector(EditorViewController.removeEmptyTracks(_:))))
        menu.addItem(.separator())
        menu.addItem(item("Hide Video", #selector(EditorViewController.toggleTrackHidden(_:))))
        menu.addItem(item("Mute Audio", #selector(EditorViewController.toggleTrackMuted(_:))))
        menu.addItem(item("Lock Track", #selector(EditorViewController.toggleTrackLocked(_:))))
        // The checkmark is the validator's (EditorViewController+Identity.swift).
        menu.addItem(item("Solo", #selector(EditorViewController.toggleTrackSolo(_:))))
        // The track's mix popover (spec §11 AU-105), no key.
        menu.addItem(
            item("Mix…", #selector(EditorViewController.showTrackMix(_:))))
        menu.addItem(submenuItem(trackMatteMenu()))
        return menu
    }

    /// Track ▸ Matte (spec §11 MT-7): `TrackMatte`'s rows, tagged with their
    /// case index, checked by the validator for the current track's mode.
    private func trackMatteMenu() -> NSMenu {
        let menu = NSMenu(title: "Matte")
        for (index, mode) in TrackMatte.allCases.enumerated() {
            menu.addItem(
                tagged(mode.displayName, #selector(EditorViewController.setTrackMatte(_:)), index))
        }
        return menu
    }

    private func markMenu() -> NSMenu {
        let menu = NSMenu(title: "Mark")
        // M, I and O are bare keys (spec §9), handled in keyDown.
        menu.addItem(item("Add Marker", #selector(EditorViewController.addMarker(_:))))
        menu.addItem(.separator())
        menu.addItem(item("Set In", #selector(EditorViewController.setInPoint(_:))))
        menu.addItem(item("Set Out", #selector(EditorViewController.setOutPoint(_:))))
        menu.addItem(
            item("Clear Range", #selector(EditorViewController.clearInOutRange(_:)), "x", [.option]))
        menu.addItem(.separator())
        menu.addItem(item("Next Marker", #selector(EditorViewController.nextMarker(_:))))
        menu.addItem(item("Previous Marker", #selector(EditorViewController.previousMarker(_:))))
        return menu
    }

    /// The queue's window sets `isExcludedFromWindowsMenu`, and it has to: this
    /// menu is `NSApp.windowsMenu`, so AppKit appends a row for every window it
    /// can see, titled after the window — and "Export Queue" would appear
    /// twice, once as the item below and once as AppKit's own.
    ///
    /// No key equivalent. Spec §9's "proposed, not yet bound" table claims no
    /// row for phase 7e, and every bare letter belongs to the editor's own
    /// `keyDown`.
    private func windowMenu() -> NSMenu {
        let menu = NSMenu(title: "Window")
        menu.addItem(item("Minimize", #selector(NSWindow.performMiniaturize(_:)), "m"))
        menu.addItem(item("Zoom", #selector(NSWindow.performZoom(_:))))
        menu.addItem(.separator())
        menu.addItem(item("Export Queue", #selector(showExportQueue(_:))))
        menu.addItem(.separator())
        menu.addItem(item("Bring All to Front", #selector(NSApplication.arrangeInFront(_:))))
        return menu
    }

    private func helpMenu() -> NSMenu {
        let menu = NSMenu(title: "Help")
        menu.addItem(item("Frame Job Help", #selector(AppDelegate.showHelpSite(_:))))
        menu.addItem(
            item("Graphics Reference", #selector(AppDelegate.showGraphicsReference(_:))))
        return menu
    }
}
