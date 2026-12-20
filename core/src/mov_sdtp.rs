//! An AV1 track's disposable-sample table (spec §11 #216-S). ffmpeg's MP4 and QuickTime
//! muxers write an `sdtp` for an SVT-AV1 track that calls a temporal unit holding a hidden
//! reference frame "depended on by no other sample" (`sample_is_depended_on` 2), and
//! AVFoundation skips such samples when it seeks: on macOS 27.3 with a hardware AV1 decoder,
//! every frame between two keyframes of a reordered stream then fails to decode (`-11821`).
//! The same file with that table read as `free` seeks and plays correctly, so the import
//! copies it and renames the table's type in the copy: four bytes, no size and no offset
//! moves, wherever the `moov` lies.

use std::fs::{File, OpenOptions};
use std::io::{Seek, SeekFrom, Write};
use std::path::Path;

use crate::mov_box::{boxes, find, read_moov, tables_of};

/// The file offset of the type of each `av01` track's `sdtp` that marks a sample as
/// depended on by none (its entries are one byte each after the version and flags, the
/// `sample_is_depended_on` field in bits 3–2).
fn disposable_tables(file: &mut File) -> Result<Vec<u64>, String> {
    let (moov_at, moov, _) = read_moov(file)?;
    let top = boxes(&moov, 0, moov.len())?;
    let body = top.first().ok_or("its moov is empty")?.body.clone();
    let mut out = Vec::new();
    for table in tables_of(&moov, body.start, body.end)? {
        if &table.entry != b"av01" {
            continue;
        }
        let Some(sdtp) = find(&table.children, b"sdtp") else {
            continue;
        };
        let entries = moov.get(sdtp.body.start + 4..sdtp.body.end).unwrap_or(&[]);
        if entries.iter().any(|b| (b >> 2) & 3 == 2) {
            out.push(moov_at + sdtp.start as u64 + 4);
        }
    }
    Ok(out)
}

/// Whether the movie at `path` has an AV1 track whose `sdtp` marks a sample disposable.
/// False for a file that is not a movie the reader can walk.
pub fn has_disposable_av1(path: &Path) -> bool {
    let Ok(mut file) = File::open(path) else {
        return false;
    };
    disposable_tables(&mut file)
        .map(|t| !t.is_empty())
        .unwrap_or(false)
}

/// Renames each such `sdtp` of the movie at `path` to `free`, in place; answers how many.
pub fn drop_disposable_av1(path: &Path) -> Result<usize, String> {
    let mut file = OpenOptions::new()
        .read(true)
        .write(true)
        .open(path)
        .map_err(|e| format!("it could not be opened ({e})"))?;
    let at = disposable_tables(&mut file)?;
    for offset in &at {
        file.seek(SeekFrom::Start(*offset))
            .map_err(|e| e.to_string())?;
        file.write_all(b"free")
            .map_err(|e| format!("it could not be written ({e})"))?;
    }
    Ok(at.len())
}
