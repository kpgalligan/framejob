//! `rc_container_prime_aac` (spec §11 #216-R as amended 2026-12-19): a finished copy's AAC
//! track gets one edit starting at the encoder delay and a `roll` group of distance −1, its
//! `tkhd` and the `mvhd` durations follow, and nothing else in the file moves. Movies are
//! built here box by box and read back with this file's own reader, through the FFI.

use std::ffi::{c_char, CString};
use std::path::{Path, PathBuf};
use std::ptr;

use framejob_core::ffi::rc_string_free;
use framejob_core::ffi_container::rc_container_prime_aac;

// ---- writing a movie --------------------------------------------------------------------

fn bx(kind: &[u8; 4], body: &[u8]) -> Vec<u8> {
    let mut out = ((body.len() + 8) as u32).to_be_bytes().to_vec();
    out.extend_from_slice(kind);
    out.extend_from_slice(body);
    out
}

fn cat(parts: &[Vec<u8>]) -> Vec<u8> {
    parts.concat()
}

fn be32(v: u32) -> Vec<u8> {
    v.to_be_bytes().to_vec()
}

/// An `mvhd` or `mdhd` body, version 0: dates 0, then `scale` and `duration`.
fn header(scale: u32, duration: u32, tail: usize) -> Vec<u8> {
    cat(&[vec![0; 12], be32(scale), be32(duration), vec![0; tail]])
}

fn tkhd(id: u32, duration: u32) -> Vec<u8> {
    bx(
        b"tkhd",
        &cat(&[
            vec![0; 12],
            be32(id),
            vec![0; 4],
            be32(duration),
            vec![0; 60],
        ]),
    )
}

fn elst(duration: u32, media_time: i32) -> Vec<u8> {
    bx(
        b"edts",
        &bx(
            b"elst",
            &cat(&[
                vec![0; 4],
                be32(1),
                be32(duration),
                media_time.to_be_bytes().to_vec(),
                vec![0, 1, 0, 0],
            ]),
        ),
    )
}

/// A track: `handler`, its sample entry `entry`, `samples` samples over `duration` at `scale`.
fn trak(
    id: u32,
    (handler, entry): (&[u8; 4], &[u8; 4]),
    scale: u32,
    duration: u32,
    movie: u32,
    samples: u32,
    edit: bool,
) -> Vec<u8> {
    let shown = (u64::from(duration) * u64::from(movie) / u64::from(scale)) as u32;
    let stsd = bx(b"stsd", &cat(&[vec![0; 4], be32(1), bx(entry, &[0; 8])]));
    let stbl = bx(
        b"stbl",
        &cat(&[
            stsd,
            bx(
                b"stts",
                &cat(&[vec![0; 4], be32(1), be32(samples), be32(duration / samples)]),
            ),
            bx(
                b"stsc",
                &cat(&[vec![0; 4], be32(1), be32(1), be32(samples), be32(1)]),
            ),
            bx(
                b"stsz",
                &cat(&[
                    vec![0; 4],
                    be32(0),
                    be32(samples),
                    vec![0x11; 4 * samples as usize],
                ]),
            ),
            bx(b"stco", &cat(&[vec![0; 4], be32(1), be32(36)])),
        ]),
    );
    let minf = bx(b"minf", &cat(&[bx(b"smhd", &[0; 8]), stbl]));
    let hdlr = bx(b"hdlr", &cat(&[vec![0; 8], handler.to_vec(), vec![0; 13]]));
    let mdia = bx(
        b"mdia",
        &cat(&[bx(b"mdhd", &header(scale, duration, 4)), hdlr, minf]),
    );
    let mut body = tkhd(id, shown);
    if edit {
        body.extend_from_slice(&elst(shown, 0));
    }
    body.extend_from_slice(&mdia);
    bx(b"trak", &body)
}

const MOVIE: u32 = 48000;

fn video() -> Vec<u8> {
    trak(1, (b"vide", b"avc1"), 30, 60, MOVIE, 60, true)
}

fn audio(id: u32) -> Vec<u8> {
    trak(id, (b"soun", b"mp4a"), 48000, 97280, MOVIE, 95, true)
}

/// ftyp, a 16-byte mdat, then a moov of `traks` under an mvhd at `movie`.
fn movie_file(movie: u32, traks: &[Vec<u8>]) -> Vec<u8> {
    let mvhd = bx(b"mvhd", &header(movie, 97280 * (movie / 1000) / 48, 80));
    let mut moov_body = mvhd;
    for t in traks {
        moov_body.extend_from_slice(t);
    }
    cat(&[
        bx(b"ftyp", b"qt  \0\0\0\0qt  "),
        bx(b"mdat", &[0x5a; 16]),
        bx(b"moov", &moov_body),
    ])
}

// ---- reading it back --------------------------------------------------------------------

/// (type, whole box) of each box laid end to end in `data`.
fn read(data: &[u8]) -> Vec<([u8; 4], Vec<u8>)> {
    let mut out = Vec::new();
    let mut at = 0;
    while at + 8 <= data.len() {
        let size = u32::from_be_bytes(data[at..at + 4].try_into().unwrap()) as usize;
        out.push((
            data[at + 4..at + 8].try_into().unwrap(),
            data[at..at + size].to_vec(),
        ));
        at += size;
    }
    out
}

fn child(whole: &[u8], kind: &[u8; 4]) -> Option<Vec<u8>> {
    read(&whole[8..])
        .into_iter()
        .find(|(k, _)| k == kind)
        .map(|(_, b)| b)
}

fn path_in(chain: &[u8], kinds: &[&[u8; 4]]) -> Option<Vec<u8>> {
    let mut at = chain.to_vec();
    for kind in kinds {
        at = child(&at, kind)?;
    }
    Some(at)
}

fn u32_at(b: &[u8], at: usize) -> u32 {
    u32::from_be_bytes(b[at..at + 4].try_into().unwrap())
}

fn moov_of(file: &[u8]) -> Vec<u8> {
    read(file)
        .into_iter()
        .find(|(k, _)| k == b"moov")
        .unwrap()
        .1
}

fn traks(moov: &[u8]) -> Vec<Vec<u8>> {
    read(&moov[8..])
        .into_iter()
        .filter(|(k, _)| k == b"trak")
        .map(|(_, b)| b)
        .collect()
}

// ---- the call ---------------------------------------------------------------------------

fn scratch(name: &str, bytes: &[u8]) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("mov_priming-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join(name);
    std::fs::write(&path, bytes).unwrap();
    path
}

/// The export's answer: Ok, or its clause.
fn prime(path: &Path, delay: u32) -> Result<(), String> {
    let c = CString::new(path.to_str().unwrap()).unwrap();
    let mut err: *mut c_char = ptr::null_mut();
    if unsafe { rc_container_prime_aac(c.as_ptr(), delay, &mut err) } {
        assert!(err.is_null());
        return Ok(());
    }
    assert!(!err.is_null());
    let message = unsafe { std::ffi::CStr::from_ptr(err) }
        .to_string_lossy()
        .into_owned();
    unsafe { rc_string_free(err) };
    Err(message)
}

#[test]
fn the_aac_track_gets_the_delay_as_its_edit_and_a_roll_group() {
    let before = movie_file(MOVIE, &[video(), audio(2)]);
    let path = scratch("primed.mov", &before);
    prime(&path, 1024).unwrap();
    let after = std::fs::read(&path).unwrap();

    let moov_at = before.len() - moov_of(&before).len();
    assert_eq!(
        after[..moov_at],
        before[..moov_at],
        "ftyp and mdat untouched"
    );
    let moov = moov_of(&after);
    assert_eq!(
        after.len(),
        moov_at + moov.len(),
        "the file ends at the new moov"
    );

    let [v, a] = traks(&moov).try_into().unwrap();
    assert_eq!(v, video(), "the video track is byte for byte the same");

    let edit = path_in(&a, &[b"edts", b"elst"]).unwrap();
    assert_eq!(u32_at(&edit, 12), 1, "one edit");
    assert_eq!(
        u32_at(&edit, 16),
        97280 - 1024,
        "shown: the track less the delay, movie units"
    );
    assert_eq!(u32_at(&edit, 20) as i32, 1024, "media time: the delay");
    assert_eq!(&edit[24..28], &[0, 1, 0, 0], "rate 1");
    assert_eq!(
        u32_at(&child(&a, b"tkhd").unwrap(), 28),
        97280 - 1024,
        "tkhd duration"
    );
    let mvhd = child(&moov, b"mvhd").unwrap();
    assert_eq!(u32_at(&mvhd, 24), 97280 - 1024, "mvhd: the longest track");

    let stbl = path_in(&a, &[b"mdia", b"minf", b"stbl"]).unwrap();
    let sgpd = child(&stbl, b"sgpd").unwrap();
    assert_eq!(
        &sgpd[8..],
        b"\x01\x00\x00\x00roll\x00\x00\x00\x02\x00\x00\x00\x01\xff\xff"
    );
    let sbgp = child(&stbl, b"sbgp").unwrap();
    assert_eq!(
        &sbgp[8..],
        b"\x00\x00\x00\x00roll\x00\x00\x00\x01\x00\x00\x00\x5f\x00\x00\x00\x01"
    );
    let old_stbl = path_in(&audio(2), &[b"mdia", b"minf", b"stbl"]).unwrap();
    for kind in [b"stsd", b"stts", b"stsc", b"stsz", b"stco"] {
        assert_eq!(
            child(&stbl, kind),
            child(&old_stbl, kind),
            "{} kept",
            String::from_utf8_lossy(kind)
        );
    }
}

#[test]
fn a_movie_timescale_other_than_the_tracks_converts_the_edit_and_floors_it() {
    let file = movie_file(
        600,
        &[trak(1, (b"soun", b"mp4a"), 48000, 97280, 600, 95, true)],
    );
    let path = scratch("scaled.mov", &file);
    prime(&path, 1024).unwrap();
    let a = traks(&moov_of(&std::fs::read(&path).unwrap())).remove(0);
    let edit = path_in(&a, &[b"edts", b"elst"]).unwrap();
    // (97280 − 1024) × 600 / 48000 = 1203.2, floored.
    assert_eq!((u32_at(&edit, 16), u32_at(&edit, 20)), (1203, 1024));
}

#[test]
fn a_track_with_no_edit_gets_one_after_its_tkhd_and_priming_twice_changes_nothing() {
    let file = movie_file(
        MOVIE,
        &[trak(1, (b"soun", b"mp4a"), 48000, 97280, MOVIE, 95, false)],
    );
    let path = scratch("twice.mov", &file);
    prime(&path, 1024).unwrap();
    let once = std::fs::read(&path).unwrap();
    let a = traks(&moov_of(&once)).remove(0);
    let kinds: Vec<[u8; 4]> = read(&a[8..]).into_iter().map(|(k, _)| k).collect();
    assert_eq!(kinds, [*b"tkhd", *b"edts", *b"mdia"]);
    prime(&path, 1024).unwrap();
    assert_eq!(
        std::fs::read(&path).unwrap(),
        once,
        "one edit and one roll group, not two"
    );
}

#[test]
fn each_refusal_names_its_reason_and_leaves_the_file_as_it_was() {
    let cases: [(&str, Vec<u8>, u32, &str); 4] = [
        (
            "no-aac.mov",
            movie_file(MOVIE, &[video()]),
            1024,
            "it has no AAC track",
        ),
        (
            "two-aac.mov",
            movie_file(MOVIE, &[audio(1), audio(2)]),
            1024,
            "it has more than one AAC track",
        ),
        (
            "too-late.mov",
            movie_file(MOVIE, &[audio(1)]),
            97280,
            "its AAC delay of 97280 is not inside the track's 97280 samples",
        ),
        (
            "moov-first.mov",
            {
                let f = movie_file(MOVIE, &[audio(1)]);
                let moov = moov_of(&f);
                cat(&[
                    f[..20].to_vec(),
                    moov.clone(),
                    f[20..f.len() - moov.len()].to_vec(),
                ])
            },
            1024,
            "its moov is not the file's last box",
        ),
    ];
    for (name, bytes, delay, clause) in cases {
        let path = scratch(name, &bytes);
        assert_eq!(prime(&path, delay), Err(clause.to_string()), "{name}");
        assert_eq!(std::fs::read(&path).unwrap(), bytes, "{name} untouched");
    }
    let missing = std::env::temp_dir().join("mov_priming-no-such-file.mov");
    assert!(prime(&missing, 1024)
        .unwrap_err()
        .starts_with("it could not be opened ("));
}
