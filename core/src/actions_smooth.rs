//! The `smooth` action curve (format version 44, spec §11 ST-9): every
//! number an action moves passes through the keys of abutting actions as one
//! monotone cubic Hermite, beside `actions.rs` rather than in it (that file
//! is near the cap), as `actions_curves.rs` is.
//!
//! **The neighbours.** An action's before-neighbour is the first action, in
//! `ordered_actions` order, of duration > 0 that ends exactly where it
//! starts; its after-neighbour the first that starts exactly where it ends
//! ([`neighbours`]). A gap ends the chain.
//!
//! **One number** ([`smooth_number`]), with `a` the start, `b` the end, `h`
//! the duration in ticks and `d = (b − a)/h`:
//! `a + (b − a)·ease_in_out(u) + h·(m1·(u³ − 2u² + u) + m2·(u³ − u²))`, the
//! Hermite term added only when a tangent is not 0, so a lone smooth action
//! is `ease_in_out` bit for bit. A tangent is 0 at an end with no neighbour;
//! against a smooth neighbour it is the weighted harmonic mean of the two
//! slopes (PCHIP, 0 when they disagree in sign); against a linear one that
//! action's own slope, against an `ease_in` before or an `ease_out` after
//! twice it (their slope at the shared key), and 0 against any other. The
//! limiter then holds each tangent to `d`'s sign and to [`SMOOTH_LIMIT`]
//! times its size, which keeps the segment monotone, so a peak key is never
//! passed.
//!
//! **The state** ([`smooth_lerp`]) is `actions.rs`'s `lerp_at` arm for arm —
//! the same two switch points, `MAX_PATCH_DEPTH`, the list rule through the
//! two discriminant sets, a key the target lost held — with the number arm
//! above. A neighbour's value counts only when its path exists in that
//! neighbour's state through objects and equal-length lists with no
//! discriminant disagreeing on the way; otherwise that tangent is 0. Inside a
//! written filter's `settings` no name is a discriminant, as in `lerp_keys`.
//!
//! **What blends by one progress number** — a colour in OKLab, the hue
//! centre, a curve blend — takes [`smooth_progress`]: the Hermite of the
//! progress itself, linear between two neighbours and at rest at an end with
//! none.

use serde_json::{Map, Number, Value};

use crate::actions::{
    ease, number_between, ENTRY_DISCRIMINANTS, MAX_PATCH_DEPTH, OBJECT_DISCRIMINANTS, SETTINGS_KEY,
};
use crate::model::{Action, Curve};
use crate::time::Ticks;

/// The most a tangent may be, in multiples of its segment's own slope: 3 is
/// Fritsch and Carlson's bound, inside which a cubic Hermite is monotone.
pub(crate) const SMOOTH_LIMIT: f64 = 3.0;

/// A neighbour as the walk sees it: its far value (the state before a
/// before-neighbour, after an after-neighbour, at the same path), its curve
/// and its duration.
#[derive(Clone, Copy)]
pub(crate) struct Neighbour<'a> {
    pub far: &'a Value,
    pub curve: Curve,
    pub duration: Ticks,
}

impl<'a> Neighbour<'a> {
    /// `action` with its far state, when both are there.
    pub(crate) fn of(action: Option<&Action>, far: Option<&'a Value>) -> Option<Self> {
        action.zip(far).map(|(action, far)| Neighbour {
            far,
            curve: action.curve,
            duration: action.duration,
        })
    }
}

/// `action`'s before- and after-neighbours among `ordered` (module doc).
pub(crate) fn neighbours<'a>(
    ordered: &[&'a Action],
    action: &Action,
) -> (Option<&'a Action>, Option<&'a Action>) {
    let start = action.start;
    let end = action.start.saturating_add(action.duration);
    let other = |a: &&&'a Action| a.duration > 0 && !std::ptr::eq(**a, action);
    let before = ordered
        .iter()
        .filter(other)
        .find(|a| a.start.saturating_add(a.duration) == start);
    let after = ordered.iter().filter(other).find(|a| a.start == end);
    (before.copied(), after.copied())
}

/// The PCHIP tangent at a key between a segment of slope `dl` and length
/// `hl` and one of slope `dr` and length `hr`.
fn pchip(dl: f64, dr: f64, hl: f64, hr: f64) -> f64 {
    if dl * dr <= 0.0 {
        return 0.0;
    }
    let (w1, w2) = (2.0 * hr + hl, hr + 2.0 * hl);
    (w1 + w2) / (w1 / dl + w2 / dr)
}

/// `m` held to `d`'s sign and to [`SMOOTH_LIMIT`]·|d|.
fn limited(m: f64, d: f64) -> f64 {
    if m * d <= 0.0 {
        return 0.0;
    }
    m.clamp(-SMOOTH_LIMIT * d.abs(), SMOOTH_LIMIT * d.abs())
}

/// One number from `a` to `b` over `duration` ticks at linear progress `u`,
/// with the before-neighbour's start value, curve and duration and the
/// after-neighbour's end value, curve and duration (module doc).
pub(crate) fn smooth_number(
    a: f64,
    b: f64,
    duration: Ticks,
    before: Option<(f64, Curve, Ticks)>,
    after: Option<(f64, Curve, Ticks)>,
    u: f64,
) -> f64 {
    let u = if u.is_nan() { 0.0 } else { u.clamp(0.0, 1.0) };
    let h = duration as f64;
    let d = (b - a) / h;
    let m1 = match before {
        None => 0.0,
        Some((p0, curve, hb)) => {
            let d0 = (a - p0) / hb as f64;
            match curve {
                Curve::Smooth => pchip(d0, d, hb as f64, h),
                Curve::Linear => d0,
                Curve::EaseIn => 2.0 * d0,
                _ => 0.0,
            }
        }
    };
    let m2 = match after {
        None => 0.0,
        Some((p3, curve, hn)) => {
            let d2 = (p3 - b) / hn as f64;
            match curve {
                Curve::Smooth => pchip(d, d2, h, hn as f64),
                Curve::Linear => d2,
                Curve::EaseOut => 2.0 * d2,
                _ => 0.0,
            }
        }
    };
    let (m1, m2) = (limited(m1, d), limited(m2, d));
    let mut value = a + (b - a) * ease(Curve::EaseInOut, u);
    if m1 != 0.0 || m2 != 0.0 {
        let (u2, u3) = (u * u, u * u * u);
        value += h * (m1 * (u3 - 2.0 * u2 + u) + m2 * (u3 - u2));
    }
    value
}

/// The progress `w` of what blends by one number (module doc): the Hermite
/// of the progress from 0 to 1, tangent 0 at an end with no neighbour and 1
/// at an end with one.
pub(crate) fn smooth_progress(u: f64, before: bool, after: bool) -> f64 {
    let u = if u.is_nan() { 0.0 } else { u.clamp(0.0, 1.0) };
    match (before, after) {
        (false, false) => ease(Curve::Smooth, u),
        (true, true) => u,
        (false, true) => 2.0 * u * u - u * u * u,
        (true, false) => u + u * u - u * u * u,
    }
}

/// `from` toward `to` at linear progress `u` along the smooth curve, the
/// neighbours' far states beside them (module doc).
pub(crate) fn smooth_lerp(
    from: &Value,
    to: &Value,
    duration: Ticks,
    before: Option<Neighbour<'_>>,
    after: Option<Neighbour<'_>>,
    u: f64,
) -> Value {
    let u = if u.is_nan() { 0.0 } else { u.clamp(0.0, 1.0) };
    let walk = Walk { duration, u };
    walk.at(from, to, before, after, 0)
}

struct Walk {
    duration: Ticks,
    u: f64,
}

/// True when `a` and `b` both name one of `keys` and name it differently.
fn disagree(a: &Map<String, Value>, b: &Map<String, Value>, keys: &[&str]) -> bool {
    keys.iter()
        .any(|key| matches!((a.get(*key), b.get(*key)), (Some(x), Some(y)) if x != y))
}

/// The neighbour, kept only when its far value is an object agreeing with
/// both `a` and `b` on `keys`.
fn agreeing<'a>(
    n: Option<Neighbour<'a>>,
    a: &Map<String, Value>,
    b: &Map<String, Value>,
    keys: &[&str],
) -> Option<Neighbour<'a>> {
    let n = n?;
    let far = n.far.as_object()?;
    (!disagree(far, a, keys) && !disagree(far, b, keys)).then_some(n)
}

/// The neighbour one step down, at `far`'s value for `step`.
fn down<'a>(
    n: Option<Neighbour<'a>>,
    step: impl FnOnce(&'a Value) -> Option<&'a Value>,
) -> Option<Neighbour<'a>> {
    let n = n?;
    Some(Neighbour {
        far: step(n.far)?,
        ..n
    })
}

impl Walk {
    fn at<'a>(
        &self,
        from: &Value,
        to: &Value,
        before: Option<Neighbour<'a>>,
        after: Option<Neighbour<'a>>,
        depth: u32,
    ) -> Value {
        if self.u >= 1.0 {
            return to.clone();
        }
        if self.u <= 0.0 || depth >= MAX_PATCH_DEPTH {
            return from.clone();
        }
        match (from, to) {
            (Value::Number(a), Value::Number(b)) => self.number(a, b, before, after),
            (Value::Array(a), Value::Array(b)) if a.len() == b.len() => {
                let len = a.len();
                let item = |n: Option<Neighbour<'a>>, i: usize| {
                    down(n, |far| far.as_array().filter(|l| l.len() == len)?.get(i))
                };
                Value::Array(
                    a.iter()
                        .zip(b.iter())
                        .enumerate()
                        .map(|(i, (x, y))| {
                            self.entry(x, y, item(before, i), item(after, i), depth + 1)
                        })
                        .collect(),
                )
            }
            (Value::Object(a), Value::Object(b)) if disagree(a, b, &OBJECT_DISCRIMINANTS) => {
                from.clone()
            }
            (Value::Object(a), Value::Object(b)) => {
                let before = agreeing(before, a, b, &OBJECT_DISCRIMINANTS);
                let after = agreeing(after, a, b, &OBJECT_DISCRIMINANTS);
                self.keys(a, b, before, after, depth)
            }
            _ => from.clone(),
        }
    }

    /// The object arm past the discriminants' test, as `actions.rs`'s
    /// `lerp_keys`.
    fn keys<'a>(
        &self,
        a: &Map<String, Value>,
        b: &Map<String, Value>,
        before: Option<Neighbour<'a>>,
        after: Option<Neighbour<'a>>,
        depth: u32,
    ) -> Value {
        let mut out = Map::new();
        for (key, from_value) in a {
            let near = |n| down(n, |far: &'a Value| far.get(key));
            let (before, after) = (near(before), near(after));
            let value = match (from_value, b.get(key)) {
                (Value::Object(x), Some(Value::Object(y)))
                    if key == SETTINGS_KEY && depth + 1 < MAX_PATCH_DEPTH =>
                {
                    self.keys(x, y, before, after, depth + 1)
                }
                (_, Some(to_value)) => self.at(from_value, to_value, before, after, depth + 1),
                // A key the target lost: nothing to move toward.
                (_, None) => from_value.clone(),
            };
            out.insert(key.clone(), value);
        }
        Value::Object(out)
    }

    /// One list entry, under [`ENTRY_DISCRIMINANTS`] as `lerp_entry` is.
    fn entry<'a>(
        &self,
        from: &Value,
        to: &Value,
        before: Option<Neighbour<'a>>,
        after: Option<Neighbour<'a>>,
        depth: u32,
    ) -> Value {
        if let (Value::Object(a), Value::Object(b)) = (from, to) {
            if disagree(a, b, &ENTRY_DISCRIMINANTS) {
                return from.clone();
            }
            let before = agreeing(before, a, b, &ENTRY_DISCRIMINANTS);
            let after = agreeing(after, a, b, &ENTRY_DISCRIMINANTS);
            return self.at(from, to, before, after, depth);
        }
        self.at(from, to, before, after, depth)
    }

    fn number(
        &self,
        a: &Number,
        b: &Number,
        before: Option<Neighbour<'_>>,
        after: Option<Neighbour<'_>>,
    ) -> Value {
        let (Some(x), Some(y)) = (a.as_f64(), b.as_f64()) else {
            return Value::Number(a.clone());
        };
        let side = |n: Option<Neighbour<'_>>| {
            n.and_then(|n| n.far.as_f64().map(|p| (p, n.curve, n.duration)))
        };
        let value = smooth_number(x, y, self.duration, side(before), side(after), self.u);
        number_between(a, b, value)
    }
}
