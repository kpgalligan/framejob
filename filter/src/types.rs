//! What `values.rs` counts from: the file's words, and the types they write, read off the text
//! before naga (spec §11 WF-9 (q), (r)).

use std::collections::BTreeMap;

use crate::refusal::{Refusal, Stage};
use crate::scan::blanks;
use crate::work::WORK_CEILING;

const UNTYPED: &str = "an array's type is written with its length, as in array<f32, 4>";
const LENGTH: &str = "an array's length is a whole number, as in array<f32, 16>, or the name of a \
                      constant that is one, as in const TAPS = 16;";

/// What a type or a constant holds: a count of its own, and so many times what each name holds.
#[derive(Default)]
pub struct Holds<'a> {
    pub own: u64,
    pub names: Vec<(u64, &'a str)>,
}

impl<'a> Holds<'a> {
    pub fn count(&self, of: impl Fn(&str) -> u64) -> u64 {
        let each = self.names.iter();
        let sum = each.fold(self.own, |sum, (times, name)| {
            sum.saturating_add(times.saturating_mul(of(name)))
        });
        sum.min(WORK_CEILING)
    }

    fn add(&mut self, other: Holds<'a>) {
        self.own = self.own.saturating_add(other.own);
        self.names.extend(other.names);
    }

    /// An array of this many. One of one is still one level more to walk.
    fn times(mut self, length: u64) -> Self {
        if length < 2 {
            self.own = self.own.saturating_add(1);
            return self;
        }
        self.own = self.own.saturating_mul(length);
        for (times, _) in &mut self.names {
            *times = times.saturating_mul(length);
        }
        self
    }
}

/// A run of letters, digits, `_` and every byte over 0x7F, so that no name naga reads is missed.
pub struct Word<'a> {
    pub at: usize,
    pub text: &'a str,
    /// The type an `array` opens; one with no type holds what is written in it, which counts itself.
    pub array: Option<Holds<'a>>,
    /// An `array<…>`, or a name, with `()` after it.
    pub empty: bool,
    /// A `.` stands before it: a member, or the digits after a number's point, and never a
    /// constant's name.
    pub member: bool,
    /// How many of `;` `{` `}` stand before it: words of one statement have one number.
    pub statement: usize,
}

/// The clean text, and the whole number each constant that is one stands for: the largest under its
/// name, or none when a constant of that name is anything else, because scopes are not told apart.
#[derive(Clone, Copy)]
pub struct Text<'a>(pub &'a str, pub &'a Lengths<'a>);

pub type Lengths<'a> = BTreeMap<&'a str, Option<u64>>;

/// The constants an array's length may name.
pub fn lengths(clean: &str) -> Lengths<'_> {
    static NONE: Lengths<'static> = BTreeMap::new();
    let (mut found, mut at, mut before) = (Lengths::new(), 0, "");
    let text = Text(clean, &NONE);
    while at < clean.len() {
        let word = text.word(at);
        at += word.len().max(1);
        if word.is_empty() {
            continue;
        }
        if before == "const" {
            let length = text.whole(at);
            let most = found.entry(word).or_insert(length);
            *most = most.zip(length).map(|(one, other)| one.max(other));
        }
        before = word;
    }
    found
}

/// The numbers of a vector or a matrix WGSL names; every other word is one.
pub fn predeclared(name: &str) -> u64 {
    let digit = |at: usize| match name.as_bytes().get(at) {
        Some(digit @ b'2'..=b'4') => u64::from(digit - b'0'),
        _ => 1,
    };
    match name.get(..3) {
        Some("vec") => digit(3),
        Some("mat") => digit(3) * digit(5),
        _ => 1,
    }
}

impl<'a> Text<'a> {
    fn byte(self, at: usize) -> u8 {
        self.0.as_bytes().get(at).copied().unwrap_or(b';')
    }

    fn word(self, at: usize) -> &'a str {
        let rest = self.0.as_bytes()[at..].iter();
        &self.0[at..at + rest.take_while(|byte| part(**byte)).count()]
    }

    /// Where the blanks after `at` and then `mark` end, if that is what stands there.
    fn past(self, at: usize, mark: u8) -> Option<usize> {
        let at = blanks(self.0, at);
        (self.byte(at) == mark).then_some(at + 1)
    }

    /// The `:` of each member of the struct whose body starts at `open`. No body holds another
    /// statement, so no byte is read for two structs.
    fn members(self, open: usize) -> impl Iterator<Item = usize> + 'a {
        let body = (open..self.0.len())
            .take_while(move |at| !matches!(self.byte(*at), b';' | b'{' | b'}'));
        body.filter(move |at| self.byte(*at) == b':')
    }

    /// The whole number that is all of the value of the constant whose name ends at `at`.
    fn whole(self, at: usize) -> Option<u64> {
        let named = self.past(at, b':').map(|at| blanks(self.0, at));
        let at = self.past(named.map_or(at, |at| at + self.word(at).len()), b'=')?;
        let at = blanks(self.0, at);
        let value = self.word(at);
        self.past(at + value.len(), b';')?;
        digits(value)
    }

    pub fn words(self) -> Result<Vec<Word<'a>>, Refusal> {
        let (mut words, mut at, mut statement) = (Vec::new(), 0, 0);
        let mut member = false;
        while at < self.0.len() {
            let text = self.word(at);
            if text.is_empty() {
                member = match self.byte(at) {
                    // Blanks may stand between a `.` and its member.
                    b' ' | b'\t' | b'\r' | b'\n' => member,
                    byte => byte == b'.',
                };
                statement += usize::from(matches!(self.byte(at), b';' | b'{' | b'}'));
                at += 1;
                continue;
            }
            let (mut end, mut array) = (at + text.len(), None);
            if text == "array" {
                let (holds, past) = self.array(at)?;
                (array, end) = (Some(holds), past);
            }
            let empty = self.past(end, b'(').and_then(|at| self.past(at, b')'));
            let empty = empty.is_some();
            words.push(Word {
                at,
                text,
                array,
                empty,
                member,
                statement,
            });
            member = false;
            // Every `array` is read, one inside another too.
            at += text.len();
        }
        Ok(words)
    }

    /// The file's own types.
    pub fn types(self, words: &[Word<'a>]) -> Result<BTreeMap<&'a str, Holds<'a>>, Refusal> {
        let mut types: BTreeMap<&str, Holds> = BTreeMap::new();
        for pair in words.windows(2) {
            let (name, end) = (pair[1].text, pair[1].at + pair[1].text.len());
            let mut holds = Holds::default();
            match pair[0].text {
                "alias" => {
                    if let Some(at) = self.past(end, b'=') {
                        holds = self.ty(at)?.0;
                    }
                }
                "struct" => {
                    let members: Vec<_> = match self.past(end, b'{') {
                        Some(open) => self.members(open).collect(),
                        None => continue,
                    };
                    for at in &members {
                        holds.add(self.ty(at + 1)?.0);
                    }
                    holds.own += u64::from(members.len() < 2);
                }
                _ => continue,
            }
            types.entry(name).or_default().add(holds);
        }
        Ok(types)
    }

    /// The type at `at`, and where it ends.
    fn ty(self, at: usize) -> Result<(Holds<'a>, usize), Refusal> {
        let at = blanks(self.0, at);
        let name = self.word(at);
        if name == "array" {
            return self.array(at);
        }
        let mut end = at + name.len();
        if let Some(mut inside) = self.past(end, b'<') {
            let mut depth = 1;
            while depth > 0 && !matches!(self.byte(inside), b';' | b'{' | b'}') {
                depth += usize::from(self.byte(inside) == b'<');
                depth -= usize::from(self.byte(inside) == b'>');
                inside += 1;
            }
            end = inside;
        }
        let holds = Holds {
            own: 0,
            names: vec![(1, name)],
        };
        Ok((holds, end))
    }

    /// `array<type, length>`, or `array` and its values, and where it ends. It is as deep as one
    /// statement's operators.
    fn array(self, at: usize) -> Result<(Holds<'a>, usize), Refusal> {
        let refuse = |sentence| Refusal::on_line(Stage::Limits, self.0, at, sentence);
        let end = at + "array".len();
        if self.past(end, b'(').is_some() {
            return Ok((Holds::default(), end));
        }
        let open = self.past(end, b'<');
        let (holds, end) = self.ty(open.ok_or_else(|| refuse(UNTYPED))?)?;
        let length = self.past(end, b',').ok_or_else(|| refuse(LENGTH))?;
        let length = blanks(self.0, length);
        let written = self.word(length);
        let named = || self.1.get(written).copied().flatten();
        let held = digits(written).or_else(named);
        let held = held.ok_or_else(|| refuse(LENGTH))?;
        let end = length + written.len();
        let end = self.past(end, b',').unwrap_or(end);
        let end = self.past(end, b'>').ok_or_else(|| refuse(LENGTH))?;
        Ok((holds.times(held), end))
    }
}

/// A plain whole number; one past the largest there is counts as that.
fn digits(written: &str) -> Option<u64> {
    let digits = written.strip_suffix(['u', 'i']).unwrap_or(written);
    let plain = !digits.is_empty() && digits.bytes().all(|byte| byte.is_ascii_digit());
    plain.then(|| digits.parse().unwrap_or(u64::MAX))
}

fn part(byte: u8) -> bool {
    byte.is_ascii_alphanumeric() || byte == b'_' || byte > 0x7f
}
