// app/Sources/SavedFileLock.swift — the read-only mode a save leaves behind
// (spec §11 #831).
//
// A save in place hard-links every unchanged file from the package it
// replaces. macOS keeps that package as a version of the document and takes
// the write permission off its files, noting in `attribute` which bits it
// took; a linked file is the same file in both packages, so it is locked in
// the new one too. `graphics/` is edited in place, by people's editors, so its
// files are given back: `unshare` after every save, and at the open of a package
// an older build saved. `cache/` and `media/` stay as they are.
//
// Nothing here throws: a file that cannot be helped is left as it was, and the
// save, or the open, goes on.

import Foundation

enum SavedFileLock {
    /// What macOS's version store puts on each file of a version it keeps, a
    /// file that was read-only already among them. One byte: the write bits it
    /// took, 4 the owner's, 8 the group's, 16 the others'; 0 when it took none.
    static let attribute = "com.apple.genstore.orig_perms_v1"

    /// `folder`'s files made its own: each one another folder links to is
    /// replaced by a clone (a copy where the volume cannot clone; dates kept),
    /// and each one macOS locked is unlocked.
    ///
    /// After a save, run on the package once it is in place: until then a program with the
    /// old file open, or writing by its path, writes the file both packages
    /// hold, and a clone made before would be saved without that edit. For the
    /// same reason a file that changed while it was cloned is cloned again.
    static func unshare(_ folder: URL) {
        for file in files(in: folder) {
            for _ in 0..<3 where !unshare(file: file) {}
            unlock(file: file)
        }
    }

    /// False when `file` changed under the clone, which is then thrown away.
    private static func unshare(file: URL) -> Bool {
        guard let before = status(of: file), before.st_nlink > 1 else { return true }
        let clone = file.deletingLastPathComponent()
            .appendingPathComponent(".\(UUID().uuidString).unshared")
        defer { unlink(clone.path) }
        guard copyfile(file.path, clone.path, nil, copyfile_flags_t(COPYFILE_CLONE)) == 0,
            let after = status(of: file)
        else { return true }
        guard before.st_ino == after.st_ino, before.st_size == after.st_size,
            before.st_mtimespec.tv_sec == after.st_mtimespec.tv_sec,
            before.st_mtimespec.tv_nsec == after.st_mtimespec.tv_nsec
        else { return false }
        rename(clone.path, file.path)
        return true
    }

    /// The owner's write permission added and macOS's note dropped, for a copy
    /// the app made: a copy has the mode of the file it was made from.
    static func makeWritable(_ file: URL) {
        guard let found = status(of: file) else { return }
        if found.st_mode & S_IWUSR == 0 { chmod(file.path, (found.st_mode & 0o7777) | S_IWUSR) }
        removexattr(file.path, attribute, XATTR_NOFOLLOW)
    }

    /// The write bits macOS took put back. It took none from a file a person
    /// had made read-only, so that one stays so.
    private static func unlock(file: URL) {
        var taken: UInt8 = 0
        let size = getxattr(file.path, attribute, &taken, 1, 0, XATTR_NOFOLLOW)
        // A longer note than a byte is one this build cannot read: the owner's.
        if size < 0, errno == ERANGE { taken = 4 }
        let bits = (taken & 4 != 0 ? S_IWUSR : 0) | (taken & 8 != 0 ? S_IWGRP : 0)
            | (taken & 16 != 0 ? S_IWOTH : 0)
        guard bits != 0, let found = status(of: file) else { return }
        chmod(file.path, (found.st_mode & 0o7777) | bits)
        removexattr(file.path, attribute, XATTR_NOFOLLOW)
    }

    private static func status(of file: URL) -> stat? {
        var found = stat()
        return lstat(file.path, &found) == 0 ? found : nil
    }

    /// Every regular file under `folder`, hidden ones too; a link is not followed.
    private static func files(in folder: URL) -> [URL] {
        guard let names = try? FileManager.default.subpathsOfDirectory(atPath: folder.path)
        else { return [] }
        return names.map { folder.appendingPathComponent($0) }
            .filter { status(of: $0).map { $0.st_mode & S_IFMT == S_IFREG } ?? false }
    }
}
