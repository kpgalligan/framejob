//! What a filter does not use, refused by name on the parsed module, before naga validates it
//! (spec §11 WF-9 (a)). Statements and expressions are allow-lists: one a later naga adds is
//! refused until it is read here.

use naga::{
    AddressSpace, Block, DerivativeAxis, DerivativeControl, Expression, Function, Module, Span,
    Statement, TypeInner,
};

use crate::refusal::{place, shown, Refusal, Stage};

/// Whether something naga parsed stands in the file's own `own` bytes, and not in the postlude.
pub fn theirs(span: Span, own: usize) -> bool {
    start(span).is_some_and(|start| start < own)
}

fn start(span: Span) -> Option<usize> {
    span.to_range().map(|range| range.start)
}

/// Every statement under `body`, in the text's order, on a stack of its own.
pub fn each_statement<'a>(
    body: &'a Block,
    mut visit: impl FnMut(&'a Statement, Span) -> Result<(), Refusal>,
) -> Result<(), Refusal> {
    let mut stack = vec![body.span_iter()];
    while let Some(block) = stack.last_mut() {
        let Some((statement, span)) = block.next() else {
            stack.pop();
            continue;
        };
        visit(statement, *span)?;
        // The last pushed is the first read.
        match statement {
            Statement::Block(inner) => stack.push(inner.span_iter()),
            Statement::If { accept, reject, .. } => {
                stack.push(reject.span_iter());
                stack.push(accept.span_iter());
            }
            Statement::Switch { cases, .. } => {
                stack.extend(cases.iter().rev().map(|case| case.body.span_iter()));
            }
            Statement::Loop {
                body, continuing, ..
            } => {
                stack.push(continuing.span_iter());
                stack.push(body.span_iter());
            }
            _ => {}
        }
    }
    Ok(())
}

pub fn check(module: &Module, source: &str, own: usize) -> Result<(), Refusal> {
    let refuse = |sentence: String, span: Span| {
        let refusal = Refusal::new(Stage::Contract, sentence);
        match start(span).filter(|start| *start < own) {
            Some(start) => refusal.at(source, start),
            None => refusal,
        }
    };
    if let Some((handle, value)) = module.overrides.iter().next() {
        let name = shown(value.name.as_deref().unwrap_or("(unnamed)"));
        return Err(refuse(
            format!("a filter declares no override: {name}; list it as a setting"),
            module.overrides.get_span(handle),
        ));
    }
    for (handle, global) in module.global_variables.iter() {
        let span = module.global_variables.get_span(handle);
        let memory = match global.space {
            AddressSpace::WorkGroup => "workgroup",
            AddressSpace::Storage { .. } => "storage",
            _ => continue,
        };
        if theirs(span, own) {
            let name = shown(global.name.as_deref().unwrap_or("(unnamed)"));
            return Err(refuse(
                format!("a filter does not use {memory} memory: {name}"),
                span,
            ));
        }
    }
    for (handle, ty) in module.types.iter() {
        if matches!(ty.inner, TypeInner::Atomic(_)) {
            return Err(refuse(
                "a filter does not use atomics".into(),
                module.types.get_span(handle),
            ));
        }
    }
    for (handle, function) in module.functions.iter() {
        if theirs(module.functions.get_span(handle), own) {
            statements(function, &refuse, source)?;
            expressions(function, &refuse, source)?;
        }
    }
    Ok(())
}

fn statements(
    function: &Function,
    refuse: &impl Fn(String, Span) -> Refusal,
    source: &str,
) -> Result<(), Refusal> {
    each_statement(&function.body, |statement, span| match statement {
        Statement::Emit(_)
        | Statement::Block(_)
        | Statement::If { .. }
        | Statement::Switch { .. }
        | Statement::Loop { .. }
        | Statement::Break
        | Statement::Continue
        | Statement::Return { .. }
        | Statement::Store { .. }
        | Statement::Call { .. } => Ok(()),
        Statement::Kill => Err(refuse("a filter does not use discard".into(), span)),
        Statement::Atomic { .. } => Err(refuse("a filter does not use atomics".into(), span)),
        _ => Err(refuse(
            on_line(source, span, "a filter does not use this statement"),
            span,
        )),
    })
}

fn expressions(
    function: &Function,
    refuse: &impl Fn(String, Span) -> Refusal,
    source: &str,
) -> Result<(), Refusal> {
    for (handle, expression) in function.expressions.iter() {
        let span = function.expressions.get_span(handle);
        match expression {
            Expression::Literal(_)
            | Expression::Constant(_)
            | Expression::ZeroValue(_)
            | Expression::Compose { .. }
            | Expression::Access { .. }
            | Expression::AccessIndex { .. }
            | Expression::Splat { .. }
            | Expression::Swizzle { .. }
            | Expression::FunctionArgument(_)
            | Expression::GlobalVariable(_)
            | Expression::LocalVariable(_)
            | Expression::Load { .. }
            | Expression::Unary { .. }
            | Expression::Binary { .. }
            | Expression::Select { .. }
            | Expression::Relational { .. }
            | Expression::Math { .. }
            | Expression::As { .. }
            | Expression::CallResult(_) => {}
            Expression::Derivative { axis, ctrl, .. } => {
                return Err(refuse(
                    format!("a filter does not use {}", derivative(*axis, *ctrl)),
                    span,
                ))
            }
            _ => {
                return Err(refuse(
                    on_line(source, span, "a filter does not use this expression"),
                    span,
                ))
            }
        }
    }
    Ok(())
}

fn on_line(source: &str, span: Span, sentence: &str) -> String {
    match start(span) {
        Some(start) => format!("line {}: {sentence}", place(source, start).0),
        None => sentence.to_owned(),
    }
}

fn derivative(axis: DerivativeAxis, control: DerivativeControl) -> String {
    let name = match axis {
        DerivativeAxis::X => "dpdx",
        DerivativeAxis::Y => "dpdy",
        DerivativeAxis::Width => "fwidth",
    };
    let how = match control {
        DerivativeControl::Coarse => "Coarse",
        DerivativeControl::Fine => "Fine",
        DerivativeControl::None => "",
    };
    format!("{name}{how}")
}
