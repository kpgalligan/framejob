//! C FFI: a WebM or Matroska file's index (spec §11 #216-R) — six
//! `rc_container_*` exports over `container.rs`'s `Container`, and
//! `rc_container_prime_aac` over `mov_priming.rs` for the finished copy, and
//! `rc_container_has_disposable_av1` and `rc_container_drop_disposable_av1` over
//! `mov_sdtp.rs` for an AV1 movie's copy (spec §11 #216-S), each a thin shim
//! through `ffi_util.rs`'s helpers. An `RcContainer` is opened once
//! and freed with `rc_container_free`; `rc_container_retime` is its one
//! mutation, comes before any sample is read and must have no concurrent
//! reader. After it, `rc_container_sample` and `rc_container_sample_count`
//! may be called from several threads at once (the app's rewrap reads it
//! from both pumps' queues): they only read the index.

use std::ffi::c_char;
use std::path::Path;
use std::ptr;

use crate::container::{Container, RcContainerSample};
use crate::ffi_util::{boxed, fallible_op, free_boxed, handle_get, handle_json, read_cstr};
use crate::time::Fps;

/// Opens and indexes the WebM or Matroska file at `path`, read-only. NULL
/// with the reason through `err_out` (a lowercase clause: "its DocType is
/// “x”, not webm or matroska", "track 1's CodecPrivate is … bytes, over the 1
/// MiB limit", …) when the file cannot be read as one.
///
/// # Safety
/// `path` must be NULL or a valid NUL-terminated C string; `err_out` must be
/// NULL or a valid pointer to writable `*mut c_char`, freed with
/// `rc_string_free`. The handle is freed with [`rc_container_free`].
#[no_mangle]
pub unsafe extern "C" fn rc_container_open(
    path: *const c_char,
    err_out: *mut *mut c_char,
) -> *mut Container {
    let body = || {
        let path = unsafe { read_cstr(path, "path") }?;
        Container::open(Path::new(&path))
    };
    unsafe { fallible_op(err_out, "opening a container", ptr::null_mut(), body, boxed) }
}

/// The index described as JSON (the header's keys). NULL only for NULL.
///
/// # Safety
/// `container` must be NULL or a live handle from [`rc_container_open`]. The
/// string is freed with `rc_string_free`.
#[no_mangle]
pub unsafe extern "C" fn rc_container_describe(container: *const Container) -> *mut c_char {
    unsafe { handle_json(container, |c| Some(c.describe().to_string())) }
}

/// Snaps the video to the grid of `fps_num`/`fps_den` when every frame lies
/// on it; true when it did. False for NULL, a rate either term of which is
/// not in 1…u32::MAX, or video off the grid, which keeps its raw times.
///
/// # Safety
/// `container` must be NULL or a live handle from [`rc_container_open`] that
/// no other thread is reading.
#[no_mangle]
pub unsafe extern "C" fn rc_container_retime(
    container: *mut Container,
    fps_num: i64,
    fps_den: i64,
) -> bool {
    let (Ok(num), Ok(den)) = (u32::try_from(fps_num), u32::try_from(fps_den)) else {
        return false;
    };
    if container.is_null() {
        return false;
    }
    let body = || Ok(unsafe { &mut *container }.retime(Fps { num, den }));
    unsafe { fallible_op(ptr::null_mut(), "retiming a container", false, body, |b| b) }
}

/// The copied samples of `track` (`RC_CONTAINER_VIDEO` or
/// `RC_CONTAINER_AUDIO`); 0 for NULL, another track, or one not copied.
///
/// # Safety
/// `container` must be NULL or a live handle from [`rc_container_open`].
#[no_mangle]
pub unsafe extern "C" fn rc_container_sample_count(container: *const Container, track: u32) -> u64 {
    unsafe { handle_get(container, 0, |c| Some(c.sample_count(track))) }
}

/// Writes the `index`th sample of `track`, in decode order, through `out`;
/// false (and `out` untouched) for NULL or an index past the count.
///
/// # Safety
/// `container` must be NULL or a live handle from [`rc_container_open`];
/// `out` must be NULL or point to a writable `RcContainerSample`.
#[no_mangle]
pub unsafe extern "C" fn rc_container_sample(
    container: *const Container,
    track: u32,
    index: u64,
    out: *mut RcContainerSample,
) -> bool {
    if container.is_null() || out.is_null() {
        return false;
    }
    let body = || Ok(unsafe { &*container }.sample(track, index));
    let write = |found: Option<RcContainerSample>| match found {
        Some(sample) => {
            unsafe { *out = sample };
            true
        }
        None => false,
    };
    unsafe { fallible_op(ptr::null_mut(), "reading a sample", false, body, write) }
}

/// Rewrites the finished copy at `path` so its one AAC track's edit starts at media time
/// `delay` and its sample table carries a `roll` group of distance −1
/// (`mov_priming.rs`, spec §11 #216-R as amended 2026-12-19). True when written; false with
/// a lowercase clause through `err_out` ("its moov is not the file's last box", "it has no
/// AAC track", …), the file untouched unless the clause is about writing it.
///
/// # Safety
/// `path` must be NULL or a valid NUL-terminated C string; `err_out` must be NULL or a
/// valid pointer to writable `*mut c_char`, freed with `rc_string_free`.
#[no_mangle]
pub unsafe extern "C" fn rc_container_prime_aac(
    path: *const c_char,
    delay: u32,
    err_out: *mut *mut c_char,
) -> bool {
    let body = || {
        let path = unsafe { read_cstr(path, "path") }?;
        crate::mov_priming::prime_aac_file(Path::new(&path), delay)
    };
    unsafe {
        fallible_op(err_out, "priming a copy's AAC track", false, body, |()| {
            true
        })
    }
}

/// Whether the movie at `path` has an AV1 track whose `sdtp` marks a sample depended on by
/// no other (`mov_sdtp.rs`, spec §11 #216-S). False for NULL, for a file that is not a movie
/// the core can walk, and for a caught panic.
///
/// # Safety
/// `path` must be NULL or a valid NUL-terminated C string.
#[no_mangle]
pub unsafe extern "C" fn rc_container_has_disposable_av1(path: *const c_char) -> bool {
    let body = || {
        let path = unsafe { read_cstr(path, "path") }?;
        Ok(crate::mov_sdtp::has_disposable_av1(Path::new(&path)))
    };
    unsafe {
        fallible_op(
            ptr::null_mut(),
            "reading a movie's sample tables",
            false,
            body,
            |b| b,
        )
    }
}

/// Renames each such `sdtp` of the movie at `path` to `free`, in place: four bytes each,
/// nothing else moved (`mov_sdtp.rs`, spec §11 #216-S). True when the file was walked and
/// every such table renamed (none is no error); false with a lowercase clause through
/// `err_out` ("it has no moov box", "it could not be opened (…)", …).
///
/// # Safety
/// `path` must be NULL or a valid NUL-terminated C string; `err_out` must be NULL or a
/// valid pointer to writable `*mut c_char`, freed with `rc_string_free`.
#[no_mangle]
pub unsafe extern "C" fn rc_container_drop_disposable_av1(
    path: *const c_char,
    err_out: *mut *mut c_char,
) -> bool {
    let body = || {
        let path = unsafe { read_cstr(path, "path") }?;
        crate::mov_sdtp::drop_disposable_av1(Path::new(&path))
    };
    unsafe { fallible_op(err_out, "renaming a movie's sdtp", false, body, |_| true) }
}

/// Releases a container. NULL-tolerant.
///
/// # Safety
/// `container` must be NULL or a live handle not already freed.
#[no_mangle]
pub unsafe extern "C" fn rc_container_free(container: *mut Container) {
    unsafe { free_boxed(container, "freeing a container") }
}
