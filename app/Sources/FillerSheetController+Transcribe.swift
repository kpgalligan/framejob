import AppKit

// MARK: - Sheet: the media with no filler transcript

/// Remove Filler Words' TR-7 section (spec §11 TR-2, TR-10): one row per
/// media in scope with no AssemblyAI transcript made with filler words — its
/// name, what one press would upload and cost (`CloudEstimate.describe` of
/// the very request the run sends, `FillerTranscription`), and a Transcribe
/// button — and the run that button starts.
///
/// **One media per press.** The request is the media's previous one plus
/// fillers (`FillerTranscription.options`), and the run only writes the
/// media's transcript cache: no caption is placed and no undo step is made.
/// When it lands the sheet reads its input again (`runEnded`), so the media
/// leaves the list and its fillers join the count.
///
/// **The button is disabled** with no credential (the note names Settings),
/// with no cache directory (the note says to save), with no clip that plays
/// the media from its file when the rows were built, and while any run goes
/// — except the running row's, which reads Stop and cancels it. A file lost
/// while the sheet is up keeps its row until the project changes, which leaves
/// only the note, or until a press, which uploads nothing and says the file is
/// missing, in the row and in the note.
extension FillerSheetController {

    /// The rows, made again from `input.needsTranscript`: called at open, when
    /// a run starts, when it ends, when a press finds nothing to upload, when
    /// the project changes and when the sheet is back on screen.
    func rebuildRows() {
        for view in rowsStack.arrangedSubviews {
            rowsStack.removeArrangedSubview(view)
            view.removeFromSuperview()
        }
        mediaRows = []
        runnable = []
        let snapshot = document?.editedProject.snapshot
        let maps: SourceMaps = document?.editedProject.sourceMap ?? { _ in nil }
        let urls = document?.mediaURLs() ?? [:]
        var records: [UInt32: MediaSnapshot] = [:]
        for entry in snapshot?.media ?? [] { records[entry.id] = entry }
        let textWidth = sheetWidth - sheetInset * 2 - 120
        // The running media keeps its row, and its Stop, when an edit takes it
        // out of the list: the run is paid for until it is stopped.
        let listed = Set(input.needsTranscript).union(runningMedia.map { [$0] } ?? []).sorted()
        for media in listed {
            let jobs =
                snapshot.map {
                    FillerTranscription.jobs(for: media, in: $0, urls: urls, maps: maps)
                } ?? []
            let name = NSTextField(labelWithString: records[media]?.name ?? "Media \(media)")
            name.font = DS.sans(13)
            name.textColor = DS.textStrong
            name.lineBreakMode = .byTruncatingMiddle
            name.preferredMaxLayoutWidth = textWidth
            let estimate = NSTextField(wrappingLabelWithString: "")
            estimate.font = DS.mono(11)
            estimate.textColor = DS.textMuted
            estimate.preferredMaxLayoutWidth = textWidth
            if let cache = cacheDirectory,
                let priced = FillerTranscription.estimate(
                    jobs: jobs, media: records, cacheDirectory: cache)
            {
                estimate.stringValue = CloudEstimate.describe(priced, fps: input.fps)
                estimate.toolTip = CloudEstimate.rateSentence(speakers: priced.speakers)
                runnable.insert(media)
            } else {
                estimate.stringValue = unrunnableSentence(media, urls: urls)
            }
            if media == runningMedia { estimate.stringValue = runningText }
            let button = StickerButton(
                title: "Transcribe", style: .secondary, target: self,
                action: #selector(transcribeClicked(_:)))
            let text = NSStackView(views: [name, estimate])
            text.orientation = .vertical
            text.alignment = .leading
            text.spacing = 2
            text.widthAnchor.constraint(equalToConstant: textWidth).isActive = true
            let line = NSStackView(views: [text, button])
            line.orientation = .horizontal
            line.alignment = .centerY
            line.spacing = 12
            // The row is as wide as its text and button: without it the row's
            // and `rowsStack`'s widths are ambiguous inside the section (#430).
            line.setHuggingPriority(.defaultHigh, for: .horizontal)
            rowsStack.addArrangedSubview(line)
            mediaRows.append(MediaRow(media: media, name: name, estimate: estimate, button: button))
        }
        transcribeSection.isHidden = listed.isEmpty
    }

    /// Why a row cannot run, for its estimate line.
    func unrunnableSentence(_ media: UInt32, urls: [UInt32: URL]) -> String {
        if cacheDirectory == nil { return "Save the project to transcribe it" }
        if urls[media] == nil { return "This file is missing. Relink it to transcribe it." }
        return "No clip plays this file, so it cannot be transcribed"
    }

    /// The note for the media in scope whose files are missing: they have no
    /// row, because `FillerDetector` gave them no job. Nil when none is.
    func missingNote() -> String? {
        guard let first = input.missing.first else { return nil }
        guard input.missing.count == 1 else {
            return "\(input.missing.count) files are missing, so their fillers cannot be found. "
                + "Relink them, then open this sheet again."
        }
        let name = document?.editedProject.snapshot.media(first)?.name ?? "Media \(first)"
        return "“\(name)” is missing, so its fillers cannot be found. Relink it, then open this "
            + "sheet again."
    }

    /// Whether a key resolves, through the sheet's own store and environment.
    var hasCredential: Bool {
        ModelKeys.present(.assemblyAI, store: store, environment: environment)
    }

    /// The buttons' titles and states: Stop on the running row, Transcribe
    /// on every other, enabled only when a press could run.
    func refreshRows() {
        let idle = runningMedia == nil
        let hasCredential = self.hasCredential
        for row in mediaRows {
            let title = row.media == runningMedia ? "Stop" : "Transcribe"
            if row.button.title != title {
                row.button.title = title
                row.button.invalidateIntrinsicContentSize()
            }
            if row.media == runningMedia {
                row.button.isEnabled = true
                continue
            }
            ModelKeys.mark(
                row.button, missing: hasCredential ? nil : .assemblyAI,
                enabled: idle && hasCredential && runnable.contains(row.media))
        }
    }

    /// What the rows need said: no key, and nowhere to keep a transcript.
    func transcribeNotes() -> [String] {
        guard !input.needsTranscript.isEmpty else { return [] }
        var notes: [String] = []
        if !hasCredential { notes.append(ModelKeys.sentence(.assemblyAI)) }
        if cacheDirectory == nil {
            notes.append(
                "This project has nowhere to keep its transcript cache, so it cannot be "
                    + "transcribed with AssemblyAI. Save it first.")
        }
        return notes
    }

    // MARK: - The run

    /// Transcribe on an idle row starts its run; Stop on the running row
    /// cancels it.
    @objc func transcribeClicked(_ sender: Any?) {
        guard let button = sender as? NSButton,
            let row = mediaRows.first(where: { $0.button === button })
        else { return }
        if row.media == runningMedia {
            token?.cancel()
            return
        }
        guard runningMedia == nil else {
            NSSound.beep()
            return
        }
        transcribe(media: row.media)
    }

    /// One media's paid upload, on `CloudTranscriber.run`'s own queue, with
    /// the request `FillerTranscription` builds; the completion arrives on
    /// main and goes to `runEnded`.
    func transcribe(media: UInt32) {
        guard let document = document, let cache = cacheDirectory,
            let credential = AssemblyAIConfiguration.credential(
                store: store, environment: environment)
        else {
            NSSound.beep()
            return
        }
        let client: AssemblyAIClient
        do {
            client = AssemblyAIClient(
                base: try AssemblyAIConfiguration.baseURL(defaults: defaults),
                credential: credential)
        } catch {
            lastError = error.localizedDescription
            refresh()
            return
        }
        let snapshot = document.editedProject.snapshot
        let urls = document.mediaURLs()
        let jobs = FillerTranscription.jobs(
            for: media, in: snapshot, urls: urls, maps: document.editedProject.sourceMap)
        guard !jobs.isEmpty else {
            // The row was built before the file went, so it says so now.
            let name = snapshot.media(media)?.name ?? "Media \(media)"
            lastError = urls[media] == nil
                ? "“\(name)” is missing, so nothing was uploaded. Relink it to transcribe it."
                : "No clip plays “\(name)”, so nothing was uploaded."
            rebuildRows()
            refresh()
            return
        }
        var records: [UInt32: MediaSnapshot] = [:]
        for entry in snapshot.media { records[entry.id] = entry }
        let run = CloudTranscriber(client: client, cacheDirectory: cache, media: records)
        let cancel = Transcriber.CancelToken()
        cloud = run
        token = cancel
        runStarted(media: media)
        run.run(
            jobs: jobs,
            options: FillerTranscription.options(
                for: MediaTranscript.readStamp(for: media, in: cache)),
            refresh: FillerTranscription.refresh,
            frame: max(snapshot.canvas.fps.frameDuration, 1),
            pages: CaptionPages.Request(
                style: .subtitles,
                canvas: CGSize(width: snapshot.canvas.width, height: snapshot.canvas.height)),
            cancel: cancel,
            progress: { [weak self] fraction, detail in
                DispatchQueue.main.async { self?.progressed(media, fraction, detail) }
            },
            completion: { [weak self] outcome in
                guard let self = self else { return }
                self.carryTranscript(of: media, from: cache)
                if case .failure(let error) = outcome {
                    self.runEnded(error: error)
                } else {
                    self.runEnded(error: nil)
                }
            })
    }

    /// The transcript a run wrote into `cache`, copied to the folder the
    /// document reads now: an agent's first save moves it, and the words are
    /// paid for.
    func carryTranscript(of media: UInt32, from cache: URL) {
        guard let now = cacheDirectory, now.standardizedFileURL != cache.standardizedFileURL,
            let file = MediaTranscript.read(for: media, in: cache),
            let stamp = MediaTranscript.readStamp(for: media, in: cache),
            MediaTranscript.write(file, for: media, in: now)
        else { return }
        MediaTranscript.writeStamp(stamp, for: media, in: now)
    }

    /// The running row's estimate line, while it runs.
    private func progressed(_ media: UInt32, _ fraction: Double, _ detail: String) {
        guard media == runningMedia, let row = mediaRows.first(where: { $0.media == media })
        else { return }
        let percent = "\(Int((min(max(fraction, 0), 1) * 100).rounded())) %"
        runningText = (detail.isEmpty ? "Transcribing" : detail) + " · " + percent
        row.estimate.stringValue = runningText
    }
}
