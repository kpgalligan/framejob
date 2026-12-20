//! An AAC track's encoder delay in a rewrapped copy (spec §11 #216-R as amended 2026-12-19).
//!
//! A WebM or Matroska file states AAC's encoder delay as `CodecDelay`, which puts the first
//! packet before 0. AVFoundation's passthrough writer cannot carry that: a packet before 0
//! hangs `finishWriting` on macOS 27.3, and a track it writes from 0 starts its one edit at
//! media time 0 with no `roll` sample group, for which AVFoundation drops Apple's legacy 2112
//! priming samples, whatever the edit says. So Swift writes the track from 0 and this module
//! rewrites the finished copy's `moov`: the one `soun` track whose sample entry is `mp4a`
//! gets one edit starting at media time `delay` (its `tkhd` and the `mvhd` durations follow),
//! and its `stbl` a `roll` group of distance −1 over every sample (ISO/IEC 14496-12 §10.1,
//! the AAC pre-roll ffmpeg's muxer writes). With both, AVFoundation skips exactly `delay`.
//!
//! The `moov` must be the file's last top-level box, as `AVAssetWriter` writes it unless
//! asked to optimise for the network, so no sample moves and every chunk offset holds; the
//! file is rewritten from the `moov`'s offset and cut to its new length. No sample is read.

use std::fs::OpenOptions;
use std::io::{Seek, SeekFrom, Write};
use std::path::Path;

use crate::mov_box::{boxed, boxes, find, read_moov, short, tables_of, u32_at, u64_at, Box4};

/// (timescale, duration) of an `mvhd` or `mdhd` body: version 0 holds both as 32 bits after
/// two 32-bit dates, version 1 the dates and the duration as 64 bits.
fn scale_and_duration(body: &[u8]) -> Result<(u32, u64), String> {
    match body.first() {
        Some(0) => Ok((u32_at(body, 12)?, u64::from(u32_at(body, 16)?))),
        Some(1) => Ok((u32_at(body, 20)?, u64_at(body, 24)?)),
        _ => Err("a header box has an unknown version".into()),
    }
}

/// Writes `duration` into an `mvhd` (after the timescale) or `tkhd` (after the track id and a
/// reserved word) body in place, at its version's width; a duration a version 0 box cannot
/// hold is refused.
fn set_duration(body: &mut [u8], at_v0: usize, at_v1: usize, duration: u64) -> Result<(), String> {
    match body.first() {
        Some(0) => {
            let d = u32::try_from(duration).map_err(|_| "a duration passes 32 bits".to_string())?;
            body.get_mut(at_v0..at_v0 + 4)
                .ok_or_else(short)?
                .copy_from_slice(&d.to_be_bytes());
        }
        Some(1) => {
            body.get_mut(at_v1..at_v1 + 8)
                .ok_or_else(short)?
                .copy_from_slice(&duration.to_be_bytes());
        }
        _ => return Err("a header box has an unknown version".into()),
    }
    Ok(())
}

/// The box `kind` rebuilt from `children`, each written as `each` answers (None drops it),
/// then `tail` appended.
fn rebuild(
    kind: &[u8; 4],
    children: &[Box4],
    mut each: impl FnMut(&Box4) -> Option<Vec<u8>>,
    tail: &[Vec<u8>],
) -> Result<Vec<u8>, String> {
    let mut body = Vec::new();
    for bytes in children.iter().filter_map(&mut each) {
        body.extend_from_slice(&bytes);
    }
    for extra in tail {
        body.extend_from_slice(extra);
    }
    boxed(kind, &body)
}

/// Whether the `sgpd` or `sbgp` body groups by `roll`: both hold the grouping type after
/// their version and flags.
fn groups_roll(body: &[u8]) -> bool {
    body.get(4..8) == Some(b"roll")
}

/// The `moov` (a whole box, header included) with its AAC track's edit starting at media time
/// `delay` and a `roll` group of distance −1 over its samples. Errors name what is missing:
/// no `moov`, not exactly one `soun` track with an `mp4a` entry, or a delay not inside the
/// track.
pub fn prime_aac_moov(moov: &[u8], delay: u32) -> Result<Vec<u8>, String> {
    let top = boxes(moov, 0, moov.len())?;
    let moov_box = match top.as_slice() {
        [b] if &b.kind == b"moov" => b,
        _ => return Err("it is not one moov box".into()),
    };
    let children = boxes(moov, moov_box.body.start, moov_box.body.end)?;
    let mvhd = find(&children, b"mvhd").ok_or("its moov has no mvhd")?;
    let (movie_scale, _) = scale_and_duration(&moov[mvhd.body.clone()])?;
    if movie_scale == 0 {
        return Err("its movie timescale is 0".into());
    }
    let mut aac = None;
    for table in tables_of(moov, moov_box.body.start, moov_box.body.end)? {
        if table.handler == Some(*b"soun") && &table.entry == b"mp4a" {
            if aac.is_some() {
                return Err("it has more than one AAC track".into());
            }
            aac = Some(table.trak);
        }
    }
    let index = aac.ok_or("it has no AAC track")?;
    let mut durations = Vec::new();
    let mut traks = Vec::new();
    for (i, child) in children.iter().enumerate() {
        if &child.kind != b"trak" {
            continue;
        }
        if i != index {
            let tkhd = find(&boxes(moov, child.body.start, child.body.end)?, b"tkhd")
                .map(|b| moov[b.body.clone()].to_vec())
                .ok_or("a track has no tkhd")?;
            durations.push(track_duration(&tkhd)?);
            continue;
        }
        let (trak, duration) = primed_trak(moov, child, delay, movie_scale)?;
        durations.push(duration);
        traks.push((i, trak));
    }
    let longest = durations.into_iter().max().unwrap_or(0);
    let mut body = Vec::new();
    for (i, child) in children.iter().enumerate() {
        if let Some((_, trak)) = traks.iter().find(|(j, _)| *j == i) {
            body.extend_from_slice(trak);
        } else if &child.kind == b"mvhd" {
            let mut mvhd = moov[child.body.clone()].to_vec();
            set_duration(&mut mvhd, 16, 24, longest)?;
            body.extend_from_slice(&boxed(b"mvhd", &mvhd)?);
        } else {
            body.extend_from_slice(child.whole(moov));
        }
    }
    boxed(b"moov", &body)
}

/// A `tkhd` body's duration: after its dates, track id and a reserved word.
fn track_duration(tkhd: &[u8]) -> Result<u64, String> {
    match tkhd.first() {
        Some(0) => Ok(u64::from(u32_at(tkhd, 20)?)),
        Some(1) => u64_at(tkhd, 28),
        _ => Err("a tkhd has an unknown version".into()),
    }
}

/// The AAC `trak` rebuilt, and its new duration in the movie timescale.
fn primed_trak(
    moov: &[u8],
    trak: &Box4,
    delay: u32,
    movie_scale: u32,
) -> Result<(Vec<u8>, u64), String> {
    let t = boxes(moov, trak.body.start, trak.body.end)?;
    let mdia = find(&t, b"mdia").ok_or("its AAC track has no mdia")?;
    let m = boxes(moov, mdia.body.start, mdia.body.end)?;
    let mdhd = find(&m, b"mdhd").ok_or("its AAC track has no mdhd")?;
    let (media_scale, media_duration) = scale_and_duration(&moov[mdhd.body.clone()])?;
    if media_scale == 0 || u64::from(delay) >= media_duration {
        return Err(format!(
            "its AAC delay of {delay} is not inside the track's {media_duration} samples"
        ));
    }
    let shown = (u128::from(media_duration - u64::from(delay)) * u128::from(movie_scale)
        / u128::from(media_scale)) as u64;
    let mut elst = vec![
        if shown > u64::from(u32::MAX) { 1 } else { 0 },
        0,
        0,
        0,
        0,
        0,
        0,
        1,
    ];
    if elst[0] == 1 {
        elst.extend_from_slice(&shown.to_be_bytes());
        elst.extend_from_slice(&i64::from(delay).to_be_bytes());
    } else {
        elst.extend_from_slice(&(shown as u32).to_be_bytes());
        elst.extend_from_slice(&(delay as i32).to_be_bytes());
    }
    elst.extend_from_slice(&[0, 1, 0, 0]);
    let edts = boxed(b"edts", &boxed(b"elst", &elst)?)?;
    let mut placed_edts = false;
    let mut body = Vec::new();
    for child in &t {
        match &child.kind {
            b"edts" => continue,
            b"tkhd" => {
                let mut tkhd = moov[child.body.clone()].to_vec();
                set_duration(&mut tkhd, 20, 28, shown)?;
                body.extend_from_slice(&boxed(b"tkhd", &tkhd)?);
                body.extend_from_slice(&edts);
                placed_edts = true;
            }
            b"mdia" => body.extend_from_slice(&primed_mdia(moov, child)?),
            _ => body.extend_from_slice(child.whole(moov)),
        }
    }
    if !placed_edts {
        return Err("its AAC track has no tkhd".into());
    }
    Ok((boxed(b"trak", &body)?, shown))
}

/// The AAC track's `mdia` with its `stbl` carrying one `roll` group of distance −1 over every
/// sample (any earlier `roll` group dropped).
fn primed_mdia(moov: &[u8], mdia: &Box4) -> Result<Vec<u8>, String> {
    let copy = |b: &Box4| b.whole(moov).to_vec();
    let m = boxes(moov, mdia.body.start, mdia.body.end)?;
    let minf = find(&m, b"minf").ok_or("its AAC track has no minf")?;
    let n = boxes(moov, minf.body.start, minf.body.end)?;
    let stbl = find(&n, b"stbl").ok_or("its AAC track has no stbl")?;
    let s = boxes(moov, stbl.body.start, stbl.body.end)?;
    let stsz = find(&s, b"stsz").ok_or("its AAC track has no stsz")?;
    let samples = u32_at(&moov[stsz.body.clone()], 8)?;
    let mut sgpd = b"\x01\x00\x00\x00roll".to_vec();
    sgpd.extend_from_slice(&2u32.to_be_bytes());
    sgpd.extend_from_slice(&1u32.to_be_bytes());
    sgpd.extend_from_slice(&(-1i16).to_be_bytes());
    let mut sbgp = b"\x00\x00\x00\x00roll".to_vec();
    sbgp.extend_from_slice(&1u32.to_be_bytes());
    sbgp.extend_from_slice(&samples.to_be_bytes());
    sbgp.extend_from_slice(&1u32.to_be_bytes());
    let groups = [boxed(b"sgpd", &sgpd)?, boxed(b"sbgp", &sbgp)?];
    let stbl_new = rebuild(
        b"stbl",
        &s,
        |b| {
            let rolls = matches!(&b.kind, b"sgpd" | b"sbgp") && groups_roll(&moov[b.body.clone()]);
            (!rolls).then(|| copy(b))
        },
        &groups,
    )?;
    let minf_new = rebuild(
        b"minf",
        &n,
        |b| {
            Some(if &b.kind == b"stbl" {
                stbl_new.clone()
            } else {
                copy(b)
            })
        },
        &[],
    )?;
    rebuild(
        b"mdia",
        &m,
        |b| {
            Some(if &b.kind == b"minf" {
                minf_new.clone()
            } else {
                copy(b)
            })
        },
        &[],
    )
}

/// Rewrites the file at `path` in place with `prime_aac_moov`: its `moov` must be its last
/// top-level box, and the file is cut to the new `moov`'s end.
pub fn prime_aac_file(path: &Path, delay: u32) -> Result<(), String> {
    let mut file = OpenOptions::new()
        .read(true)
        .write(true)
        .open(path)
        .map_err(|e| format!("it could not be opened ({e})"))?;
    let (moov_at, moov, last) = read_moov(&mut file)?;
    if !last {
        return Err("its moov is not the file's last box".into());
    }
    let primed = prime_aac_moov(&moov, delay)?;
    file.seek(SeekFrom::Start(moov_at))
        .map_err(|e| e.to_string())?;
    file.write_all(&primed)
        .map_err(|e| format!("it could not be written ({e})"))?;
    file.set_len(moov_at + primed.len() as u64)
        .map_err(|e| format!("it could not be cut ({e})"))?;
    Ok(())
}
