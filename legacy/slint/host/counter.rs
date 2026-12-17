//! Optional binary64 input for RCounterBadge. Pass both fields to precise-value.
//! Recompute when count or overflow_count changes. Visibility stays in Slint.

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CounterValue {
    pub display: String,
    pub zero: bool,
}

pub fn counter_value(count: f64, overflow_count: f64) -> CounterValue {
    let display = if count > overflow_count {
        let mut limit = number_text(overflow_count);
        limit.push('+');
        limit
    } else {
        number_text(count)
    };
    CounterValue {
        display,
        zero: count == 0.0,
    }
}

fn number_text(value: f64) -> String {
    if value == 0.0 {
        return "0".into();
    }
    if value.is_nan() {
        return "NaN".into();
    }
    if value.is_infinite() {
        return if value.is_sign_negative() {
            "-Infinity"
        } else {
            "Infinity"
        }
        .into();
    }
    if value.abs() < 1e16 && value.fract() == 0.0 {
        return (value as i64).to_string();
    }
    // Shortest round-trip gives the precision. Re-round at that precision
    // for ECMAScript ties-to-even. Near a power of two the closest decimal
    // can lie outside the asymmetric round-trip interval.
    let n = value.abs();
    let shortest = format!("{n:e}");
    let (mantissa, _) = shortest.split_once('e').unwrap();
    let precision = mantissa.len().saturating_sub(2);
    let rounded = format!("{n:.precision$e}");
    let chosen = if rounded.parse::<f64>() == Ok(n) {
        rounded
    } else {
        shortest
    };
    let (mantissa, exp) = chosen.split_once('e').unwrap();
    let exp: i32 = exp.parse().unwrap();
    let sign = if value.is_sign_negative() { "-" } else { "" };
    if !(-6..21).contains(&exp) {
        return format!("{sign}{mantissa}e{exp:+}");
    }
    let digits = mantissa.replace('.', "");
    let point = exp + 1;
    if point <= 0 {
        format!("{sign}0.{}{digits}", "0".repeat((-point) as usize))
    } else if point as usize >= digits.len() {
        format!(
            "{sign}{digits}{}",
            "0".repeat(point as usize - digits.len())
        )
    } else {
        let (left, right) = digits.split_at(point as usize);
        format!("{sign}{left}.{right}")
    }
}
