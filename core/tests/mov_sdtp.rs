//! `rc_container_has_disposable_av1` and `rc_container_drop_disposable_av1` (spec §11
//! #216-S): an AV1 track whose `sdtp` calls a sample depended on by no other is found, and
//! the drop renames that table's type to `free` and changes no other byte; a table that marks
//! nothing disposable, and any other codec's, is left alone. Movies are built here box by box,
//! through the FFI.

use std::ffi::{c_char, CStr, CString};
use std::path::{Path, PathBuf};
use std::ptr;

use framejob_core::ffi::rc_string_free;
use framejob_core::ffi_container::{
    rc_container_drop_disposable_av1, rc_container_has_disposable_av1,
};

fn bx(kind: &[u8; 4], body: &[u8]) -> Vec<u8> {
    let mut out = ((body.len() + 8) as u32).to_be_bytes().to_vec();
    out.extend_from_slice(kind);
    out.extend_from_slice(body);
    out
}

/// One `sdtp` entry from its three two-bit fields (ISO/IEC 14496-12 §8.6.4): whether the
/// sample depends on others, whether others depend on it, redundancy 0.
fn entry(depends_on: u8, is_depended_on: u8) -> u8 {
    (depends_on << 4) | (is_depended_on << 2)
}

/// A key frame, a referenced inter frame, and (when `disposable`) one depended on by none.
fn sdtp(disposable: bool) -> Vec<u8> {
    let mut entries = vec![0, 0, 0, 0, entry(2, 1), entry(1, 1)];
    entries.push(if disposable { entry(1, 2) } else { entry(1, 1) });
    bx(b"sdtp", &entries)
}

/// A track with sample entry `codec` and, when given, the `sdtp` last in its `stbl`.
fn trak(handler: &[u8; 4], codec: &[u8; 4], sdtp: Option<Vec<u8>>) -> Vec<u8> {
    let stsd = bx(
        b"stsd",
        &[vec![0; 4], 1u32.to_be_bytes().to_vec(), bx(codec, &[0; 8])].concat(),
    );
    let mut stbl = [stsd, bx(b"stsz", &[0u8; 12])].concat();
    if let Some(s) = sdtp {
        stbl.extend_from_slice(&s);
    }
    let minf = bx(b"minf", &bx(b"stbl", &stbl));
    let hdlr = bx(
        b"hdlr",
        &[vec![0; 8], handler.to_vec(), vec![0; 13]].concat(),
    );
    let mdia = bx(b"mdia", &[bx(b"mdhd", &[0; 24]), hdlr, minf].concat());
    bx(b"trak", &[bx(b"tkhd", &[0; 84]), mdia].concat())
}

/// ftyp, mdat and moov, in that order or with the moov first.
fn movie(traks: &[Vec<u8>], moov_first: bool) -> Vec<u8> {
    let moov = bx(
        b"moov",
        &[vec![bx(b"mvhd", &[0; 100])], traks.to_vec()]
            .concat()
            .concat(),
    );
    let ftyp = bx(b"ftyp", b"isom\0\0\0\0isomav01");
    let mdat = bx(b"mdat", &[0x5a; 32]);
    if moov_first {
        [ftyp, moov, mdat].concat()
    } else {
        [ftyp, mdat, moov].concat()
    }
}

/// Where each `sdtp` type sits in `file`: a plain search for the four bytes, which the
/// movies built here hold nowhere else.
fn sdtp_types(file: &[u8]) -> Vec<usize> {
    (4..file.len().saturating_sub(3))
        .filter(|&i| &file[i..i + 4] == b"sdtp")
        .collect()
}

fn scratch(name: &str, bytes: &[u8]) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("mov_sdtp-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join(name);
    std::fs::write(&path, bytes).unwrap();
    path
}

fn c(path: &Path) -> CString {
    CString::new(path.to_str().unwrap()).unwrap()
}

fn has(path: &Path) -> bool {
    unsafe { rc_container_has_disposable_av1(c(path).as_ptr()) }
}

fn drop_tables(path: &Path) -> Result<(), String> {
    let mut err: *mut c_char = ptr::null_mut();
    if unsafe { rc_container_drop_disposable_av1(c(path).as_ptr(), &mut err) } {
        assert!(err.is_null());
        return Ok(());
    }
    assert!(!err.is_null());
    let message = unsafe { CStr::from_ptr(err) }
        .to_string_lossy()
        .into_owned();
    unsafe { rc_string_free(err) };
    Err(message)
}

#[test]
fn an_av1_table_marking_a_sample_disposable_is_renamed_free_and_nothing_else_moves() {
    for moov_first in [false, true] {
        let before = movie(
            &[
                trak(b"vide", b"av01", Some(sdtp(true))),
                trak(b"soun", b"mp4a", None),
            ],
            moov_first,
        );
        let path = scratch(&format!("av1-{moov_first}.mp4"), &before);
        assert!(has(&path), "moov first: {moov_first}");
        drop_tables(&path).unwrap();
        let after = std::fs::read(&path).unwrap();
        let [at] = sdtp_types(&before).try_into().unwrap();
        let mut want = before.clone();
        want[at..at + 4].copy_from_slice(b"free");
        assert_eq!(
            after, want,
            "only the four type bytes, moov first: {moov_first}"
        );
        assert!(!has(&path), "nothing left to find");
        drop_tables(&path).unwrap();
        assert_eq!(
            std::fs::read(&path).unwrap(),
            want,
            "a second drop changes nothing"
        );
    }
}

#[test]
fn only_av1_tables_that_mark_a_sample_disposable_are_touched() {
    let both = movie(
        &[
            trak(b"vide", b"av01", Some(sdtp(true))),
            trak(b"vide", b"avc1", Some(sdtp(true))),
            trak(b"vide", b"av01", Some(sdtp(false))),
        ],
        false,
    );
    let path = scratch("mixed.mp4", &both);
    assert!(has(&path));
    drop_tables(&path).unwrap();
    let after = std::fs::read(&path).unwrap();
    let types = sdtp_types(&both);
    assert_eq!(types.len(), 3);
    assert_eq!(
        &after[types[0]..types[0] + 4],
        b"free",
        "the disposable AV1 table"
    );
    assert_eq!(
        &after[types[1]..types[1] + 4],
        b"sdtp",
        "an H.264 table is not AV1's"
    );
    assert_eq!(
        &after[types[2]..types[2] + 4],
        b"sdtp",
        "nothing disposable"
    );

    for (name, bytes) in [
        (
            "none.mp4",
            movie(&[trak(b"vide", b"av01", Some(sdtp(false)))], false),
        ),
        (
            "no-table.mp4",
            movie(&[trak(b"vide", b"av01", None)], false),
        ),
        (
            "h264.mp4",
            movie(&[trak(b"vide", b"avc1", Some(sdtp(true)))], false),
        ),
    ] {
        let path = scratch(name, &bytes);
        assert!(!has(&path), "{name}");
        drop_tables(&path).unwrap();
        assert_eq!(std::fs::read(&path).unwrap(), bytes, "{name} untouched");
    }
}

#[test]
fn a_file_that_is_not_a_movie_is_never_found_and_its_drop_names_why() {
    let text = scratch("notes.txt", b"not a movie, just words");
    assert!(!has(&text));
    assert_eq!(
        drop_tables(&text),
        Err("a top-level box runs past the file".into())
    );
    assert_eq!(std::fs::read(&text).unwrap(), b"not a movie, just words");

    let no_moov = scratch("no-moov.mp4", &bx(b"ftyp", b"isom\0\0\0\0isom"));
    assert!(!has(&no_moov));
    assert_eq!(drop_tables(&no_moov), Err("it has no moov box".into()));

    let missing = std::env::temp_dir().join("mov_sdtp-no-such-file.mp4");
    assert!(!has(&missing));
    assert!(drop_tables(&missing)
        .unwrap_err()
        .starts_with("it could not be opened ("));
}
