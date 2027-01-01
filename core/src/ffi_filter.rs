//! C FFI: the check of a written filter (spec §11 WF-9, WF-11) — four
//! `rc_filter_*` exports delegating to the `filter` crate. **The only module
//! of the core that names that crate** (WF-11 (a)): the core hands it a
//! `.fjfilter` file's bytes and hands its answer back, and neither reads a
//! file nor draws a pixel.
//!
//! An `RcFilter` is a filter that passed every check. It is immutable, so it
//! may be read and freed from any thread. The check runs on a 16 MiB thread
//! of its own (WF-9 (h)), whatever thread calls it.
//!
//! **`diag_out`** is NULL or ONE JSON object, `{"stage", "message", "line",
//! "column"}` in that order (WF-11 (g)): written on every failure and never
//! on a success. It is the crate's own refusal unchanged, or this file's,
//! stage `internal`, for a NULL `text` with a length and for a caught panic.

use std::ffi::c_char;
use std::ptr;
use std::slice;

use filter::{check, Checked};
use serde_json::json;

use crate::ffi_util::{boxed, fallible_op_wrapped, free_boxed, handle_json};

/// A checked filter: its description and its Metal.
pub struct RcFilter {
    checked: Checked,
}

/// A failure of this file's own, shaped as the crate shapes a refusal.
fn internal(why: String) -> String {
    json!({
        "stage": "internal",
        "message": format!("this filter could not be checked: {why}"),
        "line": null,
        "column": null,
    })
    .to_string()
}

/// Checks the `len` bytes at `text` as one `.fjfilter` file. NULL with the
/// refusal through `diag_out` on failure. NULL with a `len` of 0 is the empty
/// file, which the crate refuses in its own sentence.
///
/// # Safety
/// `text` must be NULL or point to `len` readable bytes, unchanged during the
/// call; `diag_out` must be NULL or a valid pointer to writable `*mut
/// c_char`, freed with `rc_string_free`. The handle is freed with
/// [`rc_filter_free`].
#[no_mangle]
pub unsafe extern "C" fn rc_filter_compile(
    text: *const u8,
    len: usize,
    diag_out: *mut *mut c_char,
) -> *mut RcFilter {
    let body = || {
        let bytes: &[u8] = match (text.is_null(), len) {
            (true, 0) => &[],
            (true, _) => return Err(internal("text is NULL".to_string())),
            (false, _) => unsafe { slice::from_raw_parts(text, len) },
        };
        match check(bytes) {
            Ok(checked) => Ok(RcFilter { checked }),
            Err(refusal) => Err(refusal.to_json()),
        }
    };
    unsafe {
        fallible_op_wrapped(
            diag_out,
            "checking a filter",
            ptr::null_mut(),
            body,
            boxed,
            internal,
        )
    }
}

/// The filter's description as JSON: its block, each setting's offset, each
/// pass's entry point and cost. NULL only for NULL.
///
/// # Safety
/// `filter` must be NULL or a live handle from [`rc_filter_compile`]. The
/// string is freed with `rc_string_free`.
#[no_mangle]
pub unsafe extern "C" fn rc_filter_describe(filter: *const RcFilter) -> *mut c_char {
    unsafe { handle_json(filter, |f| Some(f.checked.describe().to_owned())) }
}

/// The filter's Metal, the only text of a filter's that may be compiled
/// (WF-9). NULL only for NULL.
///
/// # Safety
/// `filter` must be NULL or a live handle from [`rc_filter_compile`]. The
/// string is freed with `rc_string_free`.
#[no_mangle]
pub unsafe extern "C" fn rc_filter_metal(filter: *const RcFilter) -> *mut c_char {
    unsafe { handle_json(filter, |f| Some(f.checked.metal().to_owned())) }
}

/// Releases a filter. NULL-tolerant.
///
/// # Safety
/// `filter` must be NULL or a live handle from [`rc_filter_compile`] not
/// already freed.
#[no_mangle]
pub unsafe extern "C" fn rc_filter_free(filter: *mut RcFilter) {
    unsafe { free_boxed(filter, "freeing a filter") }
}
