//! What a filter may cost one pixel: the texture reads and loop steps of each pass, and its WORK,
//! every expression and statement times its loops through every call, each count saturating (spec
//! §11 WF-9 (a), (b), (j), (k)).

use std::collections::HashMap;

use naga::proc::TypeResolution;
use naga::valid::{FunctionInfo, ModuleInfo};
use naga::{Block, Expression, Function, Handle, MathFunction, Module, Statement, Type, TypeInner};

use crate::loops::Loops;
use crate::manifest::{Manifest, Pass};
use crate::postlude::pass_entry;
use crate::refusal::{grouped, place, Refusal, Stage};

pub const MAX_READS: u64 = 64;
pub const MAX_STEPS: u64 = 1_024;
/// One read of the picture, for every 16 bytes it answers.
pub const READ_WORK: u64 = 32;
/// How many times over `pow`, `exp`, the trigonometry and `sqrt` count.
pub const MATH_WORK: u64 = 4;
/// Where a count stops growing.
pub const WORK_CEILING: u64 = 1_000_000_000_000;
/// A blur step's two passes of 35 reads, whatever its reach.
pub const BLUR_STEP_READS: u64 = 70;
/// What the crate counts for `tests/fixtures/blur_step_reference.fjfilter`'s two passes.
pub const BLUR_STEP_WORK: u64 = 4_234;
/// PROVISIONAL, and so is its rule, which is before the owner (spec §11 WF-9 (o)): four times the
/// heaviest of the trial's twenty files, rounded up to the next 1,000.
pub const MAX_WORK: u64 = 29_000;

/// The bytes of a value that count as one.
const UNIT_BYTES: u64 = 16;

/// What one pass costs one pixel it draws; its work before its area.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct PassCost {
    pub reads: u64,
    pub steps: u64,
    pub work: u64,
}

impl PassCost {
    fn work(work: u64) -> Self {
        PassCost {
            work: work.min(WORK_CEILING),
            ..Default::default()
        }
    }

    fn add(self, other: PassCost) -> PassCost {
        PassCost {
            reads: self.reads.saturating_add(other.reads),
            steps: self.steps.saturating_add(other.steps),
            work: self.work.saturating_add(other.work).min(WORK_CEILING),
        }
    }

    fn max(self, other: PassCost) -> PassCost {
        PassCost {
            reads: self.reads.max(other.reads),
            steps: self.steps.max(other.steps),
            work: self.work.max(other.work),
        }
    }

    /// `count` turns of a loop whose body costs this; nesting multiplies.
    fn turned(self, count: u64) -> PassCost {
        PassCost {
            reads: self.reads.saturating_mul(count),
            steps: self.steps.max(1).saturating_mul(count),
            work: self.work.saturating_mul(count).min(WORK_CEILING),
        }
    }
}

/// Every pass's cost, in order, and the filter's work by area; each limit refused.
pub fn check(
    module: &Module,
    info: &ModuleInfo,
    source: &str,
    manifest: &Manifest,
) -> Result<(Vec<PassCost>, u64), Refusal> {
    let mut known = HashMap::new();
    // A function comes after every function it calls, so each callee is already costed.
    for (handle, function) in module.functions.iter() {
        let cost = Walk::new(module, source, function, &info[handle], &known);
        let cost = cost.block(&function.body)?;
        known.insert(handle, cost);
    }
    let mut costs = Vec::new();
    for (index, pass) in manifest.passes.iter().enumerate() {
        costs.push(match pass {
            Pass::Blur { .. } => PassCost {
                reads: BLUR_STEP_READS,
                steps: 0,
                work: BLUR_STEP_WORK,
            },
            Pass::Function { .. } => {
                let entry = entry(module, index)?;
                let function = &module.entry_points[entry].function;
                let its = info.get_entry_point(entry);
                let cost =
                    Walk::new(module, source, function, its, &known).block(&function.body)?;
                reads_and_steps(index + 1, cost)?;
                cost
            }
        });
    }
    let mut total = 0_u64;
    let areas = costs.iter().zip(&manifest.passes).map(|(cost, pass)| {
        let share = match pass {
            Pass::Function { scale, .. } if *scale == 0.5 => 4,
            Pass::Function { scale, .. } if *scale == 0.25 => 16,
            _ => 1,
        };
        // A count that stopped growing says nothing about a smaller area.
        if cost.work >= WORK_CEILING {
            WORK_CEILING
        } else {
            cost.work.div_ceil(share)
        }
    });
    for (index, work) in areas.enumerate() {
        if work > MAX_WORK {
            return Err(refuse(format!(
                "pass {} does {} steps of work for one pixel; at most {}",
                index + 1,
                counted(work),
                grouped(MAX_WORK)
            )));
        }
        total = total.saturating_add(work).min(WORK_CEILING);
    }
    if total > MAX_WORK {
        return Err(refuse(format!(
            "the filter's passes do {} steps of work for one pixel together; at most {}",
            counted(total),
            grouped(MAX_WORK)
        )));
    }
    Ok((costs, total))
}

/// The place of a function pass's entry point in the module.
pub fn entry(module: &Module, index: usize) -> Result<usize, Refusal> {
    let name = pass_entry(index);
    let mut entries = module.entry_points.iter();
    entries
        .position(|entry| entry.name == name)
        .ok_or_else(|| Refusal::internal(&format!("no entry point {name}")))
}

fn refuse(sentence: String) -> Refusal {
    Refusal::new(Stage::Limits, sentence)
}

fn reads_and_steps(pass: usize, cost: PassCost) -> Result<(), Refusal> {
    if cost.reads > MAX_READS {
        return Err(refuse(format!(
            "pass {pass} reads the picture up to {} times for one pixel; at most {MAX_READS}",
            grouped(cost.reads)
        )));
    }
    if cost.steps > MAX_STEPS {
        return Err(refuse(format!(
            "pass {pass} runs up to {} loop steps for one pixel; at most {}",
            grouped(cost.steps),
            grouped(MAX_STEPS)
        )));
    }
    Ok(())
}

fn counted(work: u64) -> String {
    if work >= WORK_CEILING {
        format!("more than {}", grouped(WORK_CEILING))
    } else {
        format!("up to {}", grouped(work))
    }
}

/// The bytes of a type; a type too large to have a size counts as the largest there is.
pub fn bytes(module: &Module, inner: &TypeInner) -> u64 {
    u64::from(inner.try_size(module.to_ctx()).unwrap_or(u32::MAX))
}

/// What one value of a type counts, wherever it is made or copied.
fn units(module: &Module, inner: &TypeInner) -> u64 {
    bytes(module, inner).div_ceil(UNIT_BYTES).max(1)
}

struct Walk<'a> {
    module: &'a Module,
    info: &'a FunctionInfo,
    function: &'a Function,
    loops: Loops<'a>,
    known: &'a HashMap<Handle<Function>, PassCost>,
}

impl<'a> Walk<'a> {
    fn new(
        module: &'a Module,
        source: &'a str,
        function: &'a Function,
        info: &'a FunctionInfo,
        known: &'a HashMap<Handle<Function>, PassCost>,
    ) -> Self {
        Walk {
            module,
            info,
            function,
            loops: Loops {
                module,
                source,
                function,
            },
            known,
        }
    }

    fn block(&self, block: &Block) -> Result<PassCost, Refusal> {
        let mut total = PassCost::default();
        for (index, (statement, span)) in block.span_iter().enumerate() {
            let cost = match statement {
                Statement::Emit(range) => range.clone().fold(PassCost::default(), |sum, e| {
                    let (reads, weight) = weight(&self.function.expressions[e]);
                    sum.add(PassCost {
                        reads,
                        ..PassCost::work(
                            (self.value(e).saturating_mul(weight)).saturating_add(self.copied(e)),
                        )
                    })
                }),
                Statement::Block(inner) => self.block(inner)?,
                Statement::If { accept, reject, .. } => {
                    PassCost::work(1).add(self.block(accept)?.max(self.block(reject)?))
                }
                Statement::Switch { cases, .. } => {
                    let (mut worst, mut run) = (PassCost::default(), PassCost::default());
                    for case in cases {
                        run = run.add(self.block(&case.body)?);
                        worst = worst.max(run);
                        if !case.fall_through {
                            run = PassCost::default();
                        }
                    }
                    PassCost::work(1).add(worst)
                }
                Statement::Loop {
                    body,
                    continuing,
                    break_if,
                } => {
                    let before = &block[..index];
                    let count =
                        self.loops
                            .count(before, body, continuing, break_if.is_some(), *span);
                    let Some(count) = count else {
                        return Err(self.endless(span.to_range().map_or(0, |range| range.start)));
                    };
                    PassCost::work(1)
                        .add(self.block(body)?)
                        .add(self.block(continuing)?)
                        .turned(count)
                }
                Statement::Call {
                    function,
                    arguments,
                    result,
                } => {
                    let callee = &self.module.functions[*function];
                    let passed = arguments.iter().chain(result).map(|e| self.value(*e));
                    let locals = callee.local_variables.iter().map(|(_, v)| self.of(v.ty));
                    passed
                        .chain(locals)
                        .fold(PassCost::work(1).add(self.known[function]), |sum, units| {
                            sum.add(PassCost::work(units))
                        })
                }
                Statement::Store { value, .. } => PassCost::work(self.value(*value)),
                _ => PassCost::work(1),
            };
            total = total.add(cost);
        }
        Ok(total)
    }

    fn value(&self, expression: Handle<Expression>) -> u64 {
        let ty: &TypeResolution = &self.info[expression].ty;
        units(self.module, ty.inner_with(&self.module.types))
    }

    /// What the constants an emitted expression reads count, where the Metal makes them anew in it.
    fn copied(&self, expression: Handle<Expression>) -> u64 {
        // The expressions that read a value of more than 16 bytes and may answer less.
        let read = match self.function.expressions[expression] {
            Expression::Access { base, .. } | Expression::AccessIndex { base, .. } => {
                [Some(base), None]
            }
            Expression::Binary { left, right, .. } => [Some(left), Some(right)],
            Expression::Math { arg, .. } => [Some(arg), None],
            _ => [None, None],
        };
        let made = read.into_iter().flatten().filter(|e| self.made_at_use(*e));
        // One of 16 bytes or less is part of the expression it is in.
        let large = made.map(|e| self.value(e)).filter(|units| *units > 1);
        large.fold(0, u64::saturating_add)
    }

    /// Whether naga writes this constant out at each use, and not once where it is emitted: an
    /// empty value always, and a composed one it gives no name. It names one that is used twice or
    /// that a `let` holds (`back/msl/writer.rs`, `bakes_expression`).
    fn made_at_use(&self, expression: Handle<Expression>) -> bool {
        match self.function.expressions[expression] {
            Expression::ZeroValue(_) => true,
            Expression::Compose { .. } => {
                self.info[expression].ref_count < 2
                    && !self.function.named_expressions.contains_key(&expression)
            }
            _ => false,
        }
    }

    fn of(&self, ty: Handle<Type>) -> u64 {
        units(self.module, &self.module.types[ty].inner)
    }

    fn endless(&self, start: usize) -> Refusal {
        let source = self.loops.source;
        let line = place(source, start).0;
        refuse(format!(
            "line {line}: this loop has no fixed count; a loop counts from one constant to another \
             by a constant step"
        ))
        .at(source, start)
    }
}

/// An expression's reads of the picture, and how many times over each of its units counts.
fn weight(expression: &Expression) -> (u64, u64) {
    use MathFunction as Math;
    match expression {
        Expression::ImageSample { .. } | Expression::ImageLoad { .. } => (1, READ_WORK),
        Expression::Math {
            fun:
                Math::Pow
                | Math::Exp
                | Math::Exp2
                | Math::Log
                | Math::Log2
                | Math::Sin
                | Math::Cos
                | Math::Tan
                | Math::Asin
                | Math::Acos
                | Math::Atan
                | Math::Atan2
                | Math::Sinh
                | Math::Cosh
                | Math::Tanh
                | Math::Asinh
                | Math::Acosh
                | Math::Atanh
                | Math::Sqrt
                | Math::InverseSqrt,
            ..
        } => (0, MATH_WORK),
        _ => (0, 1),
    }
}
