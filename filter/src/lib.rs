//! The checker of a written filter (spec §11 WF-8, WF-9, WF-11): one `.fjfilter` text in, the
//! checked filter's description and its Metal out, or one refusal. Bytes in, text out: no file,
//! no environment, no clock, no pixel (G-2). `filter/CLAUDE.md` has the crate's rules.

#![forbid(unsafe_code)]

mod check;
mod clean;
mod contract;
mod describe;
mod loops;
mod manifest;
mod memory;
mod msl;
mod names;
mod postlude;
mod refusal;
mod scan;
mod settings;
mod types;
mod values;
mod weight;
mod work;

pub use check::{check, on_check_thread, Checked, CHECK_STACK_BYTES, NAGA};
pub use manifest::{FORMAT, MAX_BYTES, MAX_PASSES, MAX_REACH};
pub use memory::MAX_OWN_BYTES;
pub use msl::MAX_METAL_BYTES;
pub use postlude::KEPT;
pub use refusal::{Refusal, Stage};
pub use scan::{MAX_BLOCKS, MAX_BRACKETS, MAX_ELSE, MAX_FILE_OPERATORS, MAX_OPERATORS};
pub use settings::{MAX_HELP, MAX_IDENTIFIER, MAX_NAME, MAX_OPTIONS, MAX_SETTINGS};
pub use values::{MAX_TYPE_VALUES, MAX_VALUES};
pub use weight::{BUILTIN_WORK, DIVIDE_WORK, MATH_WORK, POW_WORK, READ_WORK, TRIG_WORK};
pub use work::{
    PassCost, BLUR_STEP_READS, BLUR_STEP_WORK, MAX_READS, MAX_STEPS, MAX_WORK, WORK_CEILING,
};
