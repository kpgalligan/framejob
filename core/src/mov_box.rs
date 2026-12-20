//! ISO base media boxes, read and written for the two in-place edits of a movie file the
//! core makes after AVFoundation or another program wrote it: `mov_priming.rs` (an AAC
//! track's encoder delay) and `mov_sdtp.rs` (an AV1 track's disposable-sample table). Only
//! box headers and the few header fields those edits need; never a sample.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom};

/// One box: its type, where it starts, and its body's range within the buffer it was read
/// from.
pub(crate) struct Box4 {
    pub(crate) kind: [u8; 4],
    pub(crate) start: usize,
    pub(crate) body: std::ops::Range<usize>,
}

impl Box4 {
    /// The whole box, header included.
    pub(crate) fn whole<'a>(&self, data: &'a [u8]) -> &'a [u8] {
        &data[self.start..self.body.end]
    }
}

/// The boxes laid end to end in `data[start..end]`, each with its body's range; an error
/// names a box that runs past the range or is shorter than its header.
pub(crate) fn boxes(data: &[u8], start: usize, end: usize) -> Result<Vec<Box4>, String> {
    let mut out = Vec::new();
    let mut at = start;
    while at + 8 <= end {
        let size32 = u32::from_be_bytes(data[at..at + 4].try_into().unwrap()) as u64;
        let kind: [u8; 4] = data[at + 4..at + 8].try_into().unwrap();
        let (size, header) = match size32 {
            0 => ((end - at) as u64, 8),
            1 if at + 16 <= end => (
                u64::from_be_bytes(data[at + 8..at + 16].try_into().unwrap()),
                16,
            ),
            1 => return Err("a box's 64-bit size runs past its parent".into()),
            n => (n, 8),
        };
        if size < header as u64 || at as u64 + size > end as u64 {
            return Err(format!(
                "its {} box runs past its parent",
                String::from_utf8_lossy(&kind)
            ));
        }
        out.push(Box4 {
            kind,
            start: at,
            body: at + header..at + size as usize,
        });
        at += size as usize;
    }
    Ok(out)
}

/// A box of `kind` around `body`, with a 32-bit size.
pub(crate) fn boxed(kind: &[u8; 4], body: &[u8]) -> Result<Vec<u8>, String> {
    let size = u32::try_from(body.len() + 8).map_err(|_| "a box passes 4 GiB".to_string())?;
    let mut out = Vec::with_capacity(body.len() + 8);
    out.extend_from_slice(&size.to_be_bytes());
    out.extend_from_slice(kind);
    out.extend_from_slice(body);
    Ok(out)
}

pub(crate) fn find<'a>(list: &'a [Box4], kind: &[u8; 4]) -> Option<&'a Box4> {
    list.iter().find(|b| &b.kind == kind)
}

pub(crate) fn u32_at(data: &[u8], at: usize) -> Result<u32, String> {
    data.get(at..at + 4)
        .map(|b| u32::from_be_bytes(b.try_into().unwrap()))
        .ok_or_else(short)
}

pub(crate) fn u64_at(data: &[u8], at: usize) -> Result<u64, String> {
    data.get(at..at + 8)
        .map(|b| u64::from_be_bytes(b.try_into().unwrap()))
        .ok_or_else(short)
}

pub(crate) fn short() -> String {
    "a header box ends early".into()
}

/// One track's sample table, as `tables_of` finds it.
pub(crate) struct Table {
    /// The `trak`'s index among the `moov`'s children.
    pub(crate) trak: usize,
    /// The `mdia`'s `hdlr` handler type (`soun`, `vide`, …), when it has one.
    pub(crate) handler: Option<[u8; 4]>,
    /// The `stsd`'s first sample entry type (`mp4a`, `av01`, …), zeros when it has none.
    pub(crate) entry: [u8; 4],
    /// The `stbl`'s children.
    pub(crate) children: Vec<Box4>,
}

/// The sample table of each track among the `moov` body `moov[start..end]`; a track with no
/// `mdia`, `minf` or `stbl` is passed over.
pub(crate) fn tables_of(moov: &[u8], start: usize, end: usize) -> Result<Vec<Table>, String> {
    let mut out = Vec::new();
    for (trak, b) in boxes(moov, start, end)?.iter().enumerate() {
        if &b.kind != b"trak" {
            continue;
        }
        let t = boxes(moov, b.body.start, b.body.end)?;
        let Some(mdia) = find(&t, b"mdia") else {
            continue;
        };
        let m = boxes(moov, mdia.body.start, mdia.body.end)?;
        let handler = find(&m, b"hdlr")
            .and_then(|h| moov.get(h.body.start + 8..h.body.start + 12))
            .map(|b| b.try_into().unwrap());
        let Some(minf) = find(&m, b"minf") else {
            continue;
        };
        let n = boxes(moov, minf.body.start, minf.body.end)?;
        let Some(stbl) = find(&n, b"stbl") else {
            continue;
        };
        let children = boxes(moov, stbl.body.start, stbl.body.end)?;
        let entry = find(&children, b"stsd")
            .and_then(|d| moov.get(d.body.start + 12..d.body.start + 16))
            .map(|b| b.try_into().unwrap())
            .unwrap_or([0; 4]);
        out.push(Table {
            trak,
            handler,
            entry,
            children,
        });
    }
    Ok(out)
}

/// The file's `moov`: its offset, its bytes, and whether it is the file's last top-level
/// box. Errors name a box that runs past the file or a file with no `moov`.
pub(crate) fn read_moov(file: &mut File) -> Result<(u64, Vec<u8>, bool), String> {
    let length = file
        .metadata()
        .map_err(|e| format!("it could not be read ({e})"))?
        .len();
    let mut at = 0u64;
    let mut found = None;
    while at + 8 <= length {
        let mut head = [0u8; 16];
        let want = if length - at >= 16 { 16 } else { 8 };
        file.seek(SeekFrom::Start(at)).map_err(|e| e.to_string())?;
        file.read_exact(&mut head[..want])
            .map_err(|e| format!("it could not be read ({e})"))?;
        let size = match u32::from_be_bytes(head[..4].try_into().unwrap()) {
            0 => length - at,
            1 if want == 16 => u64::from_be_bytes(head[8..16].try_into().unwrap()),
            1 => return Err("its last box's size is cut short".into()),
            n => u64::from(n),
        };
        if size < 8 || at + size > length {
            return Err("a top-level box runs past the file".into());
        }
        if &head[4..8] == b"moov" {
            found = Some((at, size));
        }
        at += size;
    }
    let (moov_at, moov_size) = found.ok_or("it has no moov box")?;
    let mut moov = vec![0u8; moov_size as usize];
    file.seek(SeekFrom::Start(moov_at))
        .map_err(|e| e.to_string())?;
    file.read_exact(&mut moov)
        .map_err(|e| format!("it could not be read ({e})"))?;
    Ok((moov_at, moov, moov_at + moov_size == length))
}
