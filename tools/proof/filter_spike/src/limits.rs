//! What one pass may cost one pixel: every loop counts from one constant to another by a
//! constant step, and the texture reads and loop steps it can reach are counted through nesting
//! and calls.
//!
//! naga lowers `for (var i = A; i < B; i += C) { … }` to a `Loop` whose body starts with
//! `if i < B {} else { break; }` and whose continuing block is `i = i + C`. A is the local's own
//! initial value, or, inside another loop, a store just before this one.

use std::collections::HashMap;

use naga::{
    BinaryOperator, Block, Expression, Function, Handle, Literal, LocalVariable, Module, Span,
    Statement,
};

use crate::check::Refusal;
use crate::manifest::grouped;
use crate::Mutant;

pub const MAX_READS: u64 = 64;
pub const MAX_STEPS: u64 = 1_024;

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Cost {
    pub reads: u64,
    pub steps: u64,
}

impl Cost {
    fn add(self, other: Cost) -> Cost {
        Cost {
            reads: self.reads.saturating_add(other.reads),
            steps: self.steps.saturating_add(other.steps),
        }
    }

    fn max(self, other: Cost) -> Cost {
        Cost {
            reads: self.reads.max(other.reads),
            steps: self.steps.max(other.steps),
        }
    }

    /// `count` turns of a loop whose body costs this; nesting multiplies.
    fn turned(self, count: u64) -> Cost {
        Cost {
            reads: self.reads.saturating_mul(count),
            steps: self.steps.max(1).saturating_mul(count),
        }
    }
}

pub fn check(
    module: &Module,
    source: &str,
    passes: usize,
    mutant: Option<Mutant>,
) -> Result<Vec<Cost>, Refusal> {
    let mut known = HashMap::new();
    // A function comes after every function it calls, so each callee is already costed.
    for (handle, function) in module.functions.iter() {
        let cost = Walk {
            module,
            source,
            function,
            known: &known,
            mutant,
        }
        .block(&function.body)?;
        known.insert(handle, cost);
    }
    let mut costs = Vec::new();
    for index in 0..passes {
        let name = crate::postlude::pass_entry(index);
        let entry = module.entry_points.iter().find(|e| e.name == name);
        let function = &entry.expect("the postlude's own entry point").function;
        let cost = Walk {
            module,
            source,
            function,
            known: &known,
            mutant,
        }
        .block(&function.body)?;
        if cost.reads > MAX_READS && mutant != Some(Mutant::ReadsUncounted) {
            return Err(Refusal::new(
                "limits",
                format!(
                    "pass {} reads the picture up to {} times for one pixel; at most {MAX_READS}",
                    index + 1,
                    grouped(cost.reads)
                ),
            ));
        }
        if cost.steps > MAX_STEPS {
            return Err(Refusal::new(
                "limits",
                format!(
                    "pass {} runs up to {} loop steps for one pixel; at most {}",
                    index + 1,
                    grouped(cost.steps),
                    grouped(MAX_STEPS)
                ),
            ));
        }
        costs.push(cost);
    }
    Ok(costs)
}

struct Walk<'a> {
    module: &'a Module,
    source: &'a str,
    function: &'a Function,
    known: &'a HashMap<Handle<Function>, Cost>,
    mutant: Option<Mutant>,
}

impl Walk<'_> {
    fn block(&self, block: &Block) -> Result<Cost, Refusal> {
        let mut total = Cost::default();
        for (index, (statement, span)) in block.span_iter().enumerate() {
            let cost = match statement {
                Statement::Emit(range) => {
                    let reads = range.clone().filter(|e| {
                        matches!(
                            self.function.expressions[*e],
                            Expression::ImageSample { .. } | Expression::ImageLoad { .. }
                        )
                    });
                    Cost {
                        reads: reads.count() as u64,
                        steps: 0,
                    }
                }
                Statement::Block(inner) => self.block(inner)?,
                Statement::If { accept, reject, .. } => {
                    self.block(accept)?.max(self.block(reject)?)
                }
                Statement::Switch { cases, .. } => {
                    let (mut worst, mut run) = (Cost::default(), Cost::default());
                    for case in cases {
                        run = run.add(self.block(&case.body)?);
                        worst = worst.max(run);
                        if !case.fall_through {
                            run = Cost::default();
                        }
                    }
                    worst
                }
                Statement::Loop {
                    body,
                    continuing,
                    break_if,
                } => {
                    let before = &block[..index];
                    let count =
                        match self.count(before, body, continuing, break_if.is_some(), *span) {
                            Some(count) => count,
                            None if self.mutant == Some(Mutant::LoopUnchecked) => 1,
                            None => {
                                let line = span.location(self.source).line_number;
                                return Err(Refusal::new(
                                    "limits",
                                    format!(
                                        "line {line}: this loop has no fixed count; a loop counts \
                                     from one constant to another by a constant step"
                                    ),
                                )
                                .at(self.source, *span));
                            }
                        };
                    self.block(body)?.add(self.block(continuing)?).turned(count)
                }
                Statement::Call { function, .. } => self.known[function],
                _ => Cost::default(),
            };
            total = total.add(cost);
        }
        Ok(total)
    }

    /// The turns of a loop of the one allowed shape, or None for any other.
    fn count(
        &self,
        before: &[Statement],
        body: &Block,
        continuing: &Block,
        break_if: bool,
        span: Span,
    ) -> Option<u64> {
        if break_if || !for_var(&self.source[span.to_range()?]) {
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
                | Statement::Return { .. }
                | Statement::Kill => 0,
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

/// Whether a loop's text is `for ( var …`, comments and spaces between the words allowed.
fn for_var(text: &str) -> bool {
    let word = |text: &str, word: &str| {
        let rest = text.strip_prefix(word)?;
        let ends = !rest.starts_with(|c: char| c.is_alphanumeric() || c == '_');
        ends.then(|| skipped(rest).to_owned())
    };
    word(text, "for")
        .and_then(|rest| rest.strip_prefix('(').map(|r| skipped(r).to_owned()))
        .and_then(|rest| word(&rest, "var"))
        .is_some()
}

fn skipped(mut text: &str) -> &str {
    loop {
        text = text.trim_start();
        if let Some(rest) = text.strip_prefix("//") {
            text = rest.split_once('\n').map_or("", |(_, after)| after);
        } else if let Some(mut rest) = text.strip_prefix("/*") {
            let mut depth = 1;
            while depth > 0 {
                let Some(at) = rest.find(['*', '/']) else {
                    return "";
                };
                rest = &rest[at..];
                if let Some(after) = rest.strip_prefix("*/") {
                    (depth, rest) = (depth - 1, after);
                } else if let Some(after) = rest.strip_prefix("/*") {
                    (depth, rest) = (depth + 1, after);
                } else {
                    rest = &rest[1..];
                }
            }
            text = rest;
        } else {
            return text;
        }
    }
}
