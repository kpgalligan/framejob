#if FRAMEJOB_DEV_TOOLS
import AppKit

/// `package_command`, a DEV TOOL (spec §11 #743 (g)): the document commands AppKit adds to the
/// File menu itself, which `perform_menu_item` refuses as its own. It calls what the menu items
/// call — `duplicate()` for File ▸ Duplicate, `move(to:)` for File ▸ Rename… and Move To…, and
/// the save behind Save As…'s panel, which can name the project's own package where
/// `save_project` would make a plain save of it — and mirrors no edit. `own_media_proof.py` drives it.
///
/// Off main (`devOffMainTools`): a move and a save complete on main, which a main-thread wait would hold.
extension AgentServer {
    enum PackageCommand: String, CaseIterable { case duplicate, move, saveAs = "save_as", autosave }

    func packageCommand(_ a: [String: Any]) throws -> String {
        try requireServerThread("package_command")
        guard let command = try enumArg(a, "command", PackageCommand.self) else {
            throw ToolError(message: "Missing required argument: command")
        }
        let to = try stringArg(a, "to")
        switch command {
        case .duplicate:
            guard to == nil else {
                throw ToolError(message: "to names where move and save_as go: leave it out of duplicate.")
            }
            return try onMain {
                guard let copy = try self.target(a).duplicate() as? ProjectDocument else {
                    throw ToolError(message: "The duplicate is not a Frame Job project.")
                }
                return try self.packageAnswer(copy)
            }
        case .autosave:
            guard to == nil else {
                throw ToolError(message: "to names where move and save_as go: leave it out.")
            }
            let document = try onMain { try self.target(a) }
            return try packageAnswer(document, after: command) { finish in
                document.autosave(withImplicitCancellability: false, completionHandler: finish)
            }
        case .move, .saveAs:
            guard let to else {
                throw ToolError(message: "\(command.rawValue) needs to: the package's new path.")
            }
            let url = URL(fileURLWithPath: to)
            let document = try onMain { try self.target(a) }
            return try packageAnswer(document, after: command) { finish in
                if command == .move {
                    document.move(to: url, completionHandler: finish)
                } else {
                    document.save(
                        to: url, ofType: ProjectDocument.projectTypeIdentifier,
                        for: .saveAsOperation, completionHandler: finish)
                }
            }
        }
    }

    /// `act` on main, its completion waited for here, then the answer.
    private func packageAnswer(
        _ document: ProjectDocument, after command: PackageCommand,
        _ act: (@escaping ((any Error)?) -> Void) -> Void
    ) throws -> String {
        let done = DispatchSemaphore(value: 0)
        let box = AgentBox<(any Error)?>()
        onMain {
            act { error in
                box.value = error
                done.signal()
            }
        }
        guard done.wait(timeout: .now() + 60) == .success else {
            throw ToolError(message: "\(command.rawValue) did not finish in 60 s.")
        }
        if let error = box.value ?? nil { throw error }
        return try onMain { try self.packageAnswer(document) }
    }

    private func packageAnswer(_ document: ProjectDocument) throws -> String {
        try jsonResult([
            "ok": true, "name": document.displayName ?? "",
            "path": document.fileURL?.path ?? NSNull(),
            "autosaved": document.autosavedContentsFileURL?.path ?? NSNull(),
        ])
    }

    func packageCommandTool() -> [String: Any] {
        tool(
            "package_command",
            "DEV TOOL (absent from Distribution builds). A document command AppKit puts in the "
                + "File menu itself (spec #743): duplicate is File ▸ Duplicate, whose untitled "
                + "copy becomes the front project; move is File ▸ Rename… and Move To…, the "
                + "package moved to the path to; save_as is what Save As…'s panel does with the path "
                + "to, the project's own package included; autosave is the timed autosave, now. Answers {ok, name, path (null while "
                + "untitled), autosaved (an unsaved project's package, or null)} of the copy, "
                + "or of the project that moved or was saved.",
            [
                "command": [
                    "type": "string", "enum": PackageCommand.allCases.map(\.rawValue),
                    "description": "What to run.",
                ],
                "to": ["type": "string", "description": "The new path; only with move and save_as."],
            ],
            required: ["command"])
    }
}
#endif
