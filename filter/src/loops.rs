//! A loop's fixed count: every loop of a filter counts from one constant to another by a constant
//! step, and any other has none (spec §11 WF-9 (a)).
//!
//! naga lowers `for (var i = A; i < B; i += C) { … }` to a `Loop` whose body starts with
//! `if i < B {} else { break; }` and whose continuing block is `i = i + C`. A is the local's own
//! initial value, or, inside another loop, a store just before this one.

use naga::{
    BinaryOperator, Block, Expression, Function, Handle, Literal, LocalVariable, Module, Span,
    Statement,
};

/// One function of the module, and the text it came from (the clean one).
pub struct Loops<'a> {
    pub module: &'a Module,
    pub source: &'a str,
    pub function: &'a Function,
}

impl Loops<'_> {
    /// The turns of a loop of the one allowed shape, or None for any other. `before` is what
    /// stands before it in its block.
    pub fn count(
        &self,
        before: &[Statement],
        body: &Block,
        continuing: &Block,
        break_if: bool,
        span: Span,
    ) -> Option<u64> {
        if break_if || !for_var(self.source.get(span.to_range()?)?) {
            return None;
        }
        // The body starts with the emitted condition, then `if condition {} else { break; }`.
        let mut emitted = Vec::new();
        let mut rest = body.iter();
        let (condition, accept, reject) = loop {
            match rest.next()? {
                Statement::Emit(range) => emitted.extend(range.clone()),
                Statement::If {
                    condition,
                    accept,
                    reject,
                } => break (*condition, accept, reject),
                _ => return None,
            }
        };
        if !accept.is_empty() || !matches!(reject[..], [Statement::Break]) {
            return None;
        }
        let Expression::Binary {
            op,
            left,
            right: end,
        } = self.function.expressions[condition]
        else {
            return None;
        };
        let inclusive = match op {
            BinaryOperator::Less => false,
            BinaryOperator::LessEqual => true,
            _ => return None,
        };
        let counter = self.loaded(left).filter(|_| emitted.contains(&left))?;

        // The continuing block is exactly `counter = counter + step`, both read there.
        let mut emitted = Vec::new();
        let mut stepped = None;
        for statement in continuing.iter() {
            match *statement {
                Statement::Emit(ref range) => emitted.extend(range.clone()),
                Statement::Store { pointer, value } if stepped.is_none() => {
                    stepped = Some((pointer, value));
                }
                _ => return None,
            }
        }
        let (pointer, value) = stepped?;
        let Expression::Binary {
            op: BinaryOperator::Add,
            left,
            right: step,
        } = self.function.expressions[value]
        else {
            return None;
        };
        if self.local(pointer) != Some(counter)
            || self.loaded(left) != Some(counter)
            || !emitted.contains(&left)
        {
            return None;
        }

        // The start, and nothing else anywhere in the function that writes the counter or takes
        // its address.
        let writes = self.writes(&self.function.body, counter)?;
        let start = match self.function.local_variables[counter].init {
            Some(init) if writes == 1 => self.integer(init)?,
            None if writes == 2 => {
                before
                    .iter()
                    .rev()
                    .find_map(|statement| match *statement {
                        Statement::Store { pointer, value }
                            if self.local(pointer) == Some(counter) =>
                        {
                            Some(self.integer(value))
                        }
                        _ => None,
                    })??
            }
            _ => return None,
        };
        let named = self.function.named_expressions.keys();
        if named.into_iter().any(|e| self.local(*e) == Some(counter)) {
            return None;
        }
        turns(start, self.integer(end)?, self.integer(step)?, inclusive)
    }

    /// The stores to `counter` under `block`, or None when a statement is handed its address.
    fn writes(&self, block: &Block, counter: Handle<LocalVariable>) -> Option<usize> {
        let mut total = 0;
        for statement in block.iter() {
            total += match statement {
                Statement::Store { pointer, value } => {
                    if self.local(*value) == Some(counter) {
                        return None;
                    }
                    usize::from(self.local(*pointer) == Some(counter))
                }
                Statement::Block(inner) => self.writes(inner, counter)?,
                Statement::If { accept, reject, .. } => {
                    self.writes(accept, counter)? + self.writes(reject, counter)?
                }
                Statement::Switch { cases, .. } => {
                    let each = cases.iter().map(|case| self.writes(&case.body, counter));
                    each.sum::<Option<usize>>()?
                }
                Statement::Loop {
                    body, continuing, ..
                } => self.writes(body, counter)? + self.writes(continuing, counter)?,
                Statement::Call { arguments, .. } => {
                    if arguments.iter().any(|a| self.local(*a) == Some(counter)) {
                        return None;
                    }
                    0
                }
                Statement::Emit(_)
                | Statement::Break
                | Statement::Continue
                | Statement::Return { .. } => 0,
                // Nothing else belongs in a filter; a statement not read here is not trusted.
                _ => return None,
            };
        }
        Some(total)
    }

    fn local(&self, expression: Handle<Expression>) -> Option<Handle<LocalVariable>> {
        match self.function.expressions[expression] {
            Expression::LocalVariable(local) => Some(local),
            _ => None,
        }
    }

    fn loaded(&self, expression: Handle<Expression>) -> Option<Handle<LocalVariable>> {
        match self.function.expressions[expression] {
            Expression::Load { pointer } => self.local(pointer),
            _ => None,
        }
    }

    /// An integer literal or a `const` that is one, with the largest value its type holds.
    fn integer(&self, expression: Handle<Expression>) -> Option<(i64, i64)> {
        let literal = |e: &Expression| match *e {
            Expression::Literal(Literal::I32(v)) => Some((i64::from(v), i64::from(i32::MAX))),
            Expression::Literal(Literal::U32(v)) => Some((i64::from(v), i64::from(u32::MAX))),
            _ => None,
        };
        match self.function.expressions[expression] {
            Expression::Constant(constant) => {
                literal(&self.module.global_expressions[self.module.constants[constant].init])
            }
            ref other => literal(other),
        }
    }
}

/// The turns from `start` to `end` by `step`. A counter that could pass its type's largest value
/// wraps and never leaves, so that has no fixed count.
fn turns(start: (i64, i64), end: (i64, i64), step: (i64, i64), inclusive: bool) -> Option<u64> {
    // Each is an i32's or a u32's value, so nothing below comes near an i64's ends.
    let (start, end, step, largest) = (start.0, end.0, step.0, end.1);
    if step <= 0 {
        return None;
    }
    let span = end - start + i64::from(inclusive);
    let count = if span <= 0 {
        0
    } else {
        (span + step - 1) / step
    };
    (start + count * step <= largest).then_some(count as u64)
}

/// Whether a loop's text is `for ( var …`, blanks between the words allowed. The text is the clean
/// one, where a comment is blanks.
fn for_var(text: &str) -> bool {
    let blanks =
        |text: &'_ str| text.len() - text.trim_start_matches([' ', '\t', '\r', '\n']).len();
    let word = |from: usize, word: &str| {
        let rest = text[from..].strip_prefix(word)?;
        let ends = !rest.starts_with(|c: char| c.is_alphanumeric() || c == '_');
        ends.then(|| from + word.len() + blanks(rest))
    };
    word(0, "for")
        .filter(|at| text[*at..].starts_with('('))
        .and_then(|at| word(at + 1 + blanks(&text[at + 1..]), "var"))
        .is_some()
}
