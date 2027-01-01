//! The check's own thread: its stack, and a panic that comes back as a refusal.

use std::hint::black_box;

use filter::{on_check_thread, Stage};

#[test]
fn a_panic_is_an_internal_refusal_that_says_why() {
    let refusal = on_check_thread(|| -> u32 { panic!("the moon is out") }).unwrap_err();
    assert_eq!(refusal.stage, Stage::Internal);
    assert_eq!(
        refusal.sentence,
        "this filter could not be checked: the moon is out"
    );
    let number = 7;
    let refusal = on_check_thread(|| -> u32 { panic!("no {number}") }).unwrap_err();
    assert_eq!(refusal.sentence, "this filter could not be checked: no 7");
}

const DEEP: usize = 8 << 20;

/// Recurses until its frames cover `DEEP` bytes below `top`, and answers how far it went.
fn dive(top: usize) -> usize {
    let frame = black_box([0_u8; 1_024]);
    let covered = top - std::ptr::from_ref(&frame).addr();
    let reached = if covered >= DEEP { covered } else { dive(top) };
    // Read after the call, so the frame is kept through it.
    reached + usize::from(black_box(frame)[0])
}

#[test]
fn eight_mebibytes_of_stack_are_there_whatever_the_callers_stack() {
    let caller = std::thread::Builder::new()
        .stack_size(256 << 10)
        .spawn(|| {
            on_check_thread(|| {
                let top = black_box(0_u8);
                dive(std::ptr::from_ref(&top).addr())
            })
        })
        .unwrap();
    assert!(caller.join().unwrap().unwrap() >= DEEP);
}
