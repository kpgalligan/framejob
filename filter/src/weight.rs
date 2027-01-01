//! What one emitted expression counts: one short table of weights, each measured on the trial's
//! Mac (spec §11 WF-9 (x)). The unit is one operation on one number, about 1,350 ns of the card's
//! time for a 3840 × 2160 frame. A guard against runaways, not a model of the card.

use naga::valid::FunctionInfo;
use naga::{BinaryOperator, Expression, Function, Handle, MathFunction, Module, TypeInner};

use crate::work::units;

/// One read of the picture, whatever it answers; a scattered one costs more, and `MAX_READS` holds it.
pub const READ_WORK: u64 = 20;
/// `/` and `%`, a component.
pub const DIVIDE_WORK: u64 = 5;
/// `sqrt`, `inverseSqrt`, `exp`, `exp2`, `log` and `log2`, a component.
pub const MATH_WORK: u64 = 4;
/// `pow`, a component.
pub const POW_WORK: u64 = 8;
/// The trigonometry, plain, inverse and hyperbolic, a component.
pub const TRIG_WORK: u64 = 20;
/// Any other builtin, a component.
pub const BUILTIN_WORK: u64 = 2;

/// An emitted expression's reads of the picture and its work, before the constants it makes anew.
pub fn expression(
    module: &Module,
    function: &Function,
    info: &FunctionInfo,
    expression: Handle<Expression>,
) -> (u64, u64) {
    let inner = |e: Handle<Expression>| info[e].ty.inner_with(&module.types);
    let numbers = |e: Handle<Expression>| components(module, inner(e));
    let work = match function.expressions[expression] {
        Expression::ImageSample { .. } | Expression::ImageLoad { .. } => return (1, READ_WORK),
        Expression::Swizzle { .. } | Expression::AccessIndex { .. } => 0,
        Expression::Load { .. } => match units(module, inner(expression)) {
            1 => 0,
            copied => copied,
        },
        Expression::Access { base, .. } => indexed(module, inner(base)),
        Expression::Binary { op, left, right } => match (op, inner(left), inner(right)) {
            // A product of two matrices: its multiplications.
            (
                BinaryOperator::Multiply,
                TypeInner::Matrix { .. },
                TypeInner::Matrix { columns, .. },
            ) => numbers(left).saturating_mul(*columns as u64),
            _ => {
                let most = numbers(expression).max(numbers(left)).max(numbers(right));
                most.saturating_mul(operator(op))
            }
        },
        Expression::Math { fun, arg, .. } => {
            let most = numbers(expression).max(numbers(arg));
            most.saturating_mul(builtin(fun))
        }
        _ => numbers(expression),
    };
    (0, work)
}

/// The numbers a value holds; 1 for every 16 bytes of a type that is no scalar, vector or matrix.
fn components(module: &Module, inner: &TypeInner) -> u64 {
    match *inner {
        TypeInner::Scalar(_) => 1,
        TypeInner::Vector { size, .. } => size as u64,
        TypeInner::Matrix { columns, rows, .. } => columns as u64 * rows as u64,
        _ => units(module, inner),
    }
}

/// An index that is not a constant: the card pays for the whole array it reads or writes.
fn indexed(module: &Module, base: &TypeInner) -> u64 {
    let base = match *base {
        TypeInner::Pointer { base, .. } => &module.types[base].inner,
        _ => base,
    };
    match base {
        TypeInner::Array { .. } => units(module, base),
        _ => 1,
    }
}

fn operator(op: BinaryOperator) -> u64 {
    match op {
        BinaryOperator::Divide | BinaryOperator::Modulo => DIVIDE_WORK,
        _ => 1,
    }
}

fn builtin(fun: MathFunction) -> u64 {
    use MathFunction as Math;
    match fun {
        Math::Sqrt | Math::InverseSqrt | Math::Exp | Math::Exp2 | Math::Log | Math::Log2 => {
            MATH_WORK
        }
        Math::Pow => POW_WORK,
        Math::Sin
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
        | Math::Atanh => TRIG_WORK,
        _ => BUILTIN_WORK,
    }
}
