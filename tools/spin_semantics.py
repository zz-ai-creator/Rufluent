"""Validate native SpinButton snapshots before comparing them with Chrome AX."""
import math
import re


# Rust f64::from_str accepts ASCII decimal digits. Python float also accepts
# Unicode digits and underscores, which are not numbers in these snapshots.
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_FIELDS = ("role", "value", "valueText", "accessibleValueText", "ariaValueNow",
           "valueNow", "accessibleValueNow", "valueMin", "valueMax")


def _number(raw):
    # The four C0 separators are stripped by Python but not by Rust str::trim.
    if any(c in raw for c in "\x1c\x1d\x1e\x1f"):
        return None
    text = raw.strip()
    if not _DECIMAL.fullmatch(text):
        return None
    value = float(text)
    return value if math.isfinite(value) else None


def _optional_number(sample, key):
    value = sample[key]
    if value is None:
        return None
    if type(value) in (int, float):
        try:
            if math.isfinite(value) and float(value) == value:
                return value
        except OverflowError:
            pass
    raise ValueError(f"{key} must be null or a finite binary64 number")


def validate(sample):
    """Check one inspect semantics object or tree node from a SpinButton editor.

    Return absent, nonnumeric, clamped, zero or numeric. A missing attribute
    preserves absence even with a positive minimum. A present nonnumeric edit
    instead starts at zero before applying the limits. Never round to binary32.
    """
    if not isinstance(sample, dict):
        raise ValueError("Expected a SpinButton snapshot")
    for key in _FIELDS:
        if key not in sample:
            raise ValueError(f"Missing SpinButton field {key}")
    if sample["role"] != "SpinButton":
        raise ValueError("Expected the SpinButton role")
    if sample["valueText"] is not None and not isinstance(sample["valueText"], str):
        raise ValueError("valueText must be a string or null")
    # Range text may differ from the committed text in an edited field.
    if not isinstance(sample["value"], str) or sample["accessibleValueText"] != sample["value"]:
        raise ValueError("accessibleValueText must equal the committed editor value")
    low = _optional_number(sample, "valueMin")
    high = _optional_number(sample, "valueMax")
    if low is not None and high is not None and low > high:
        raise ValueError("valueMin exceeds valueMax")
    number = _optional_number(sample, "valueNow")
    accessible = _optional_number(sample, "accessibleValueNow")
    raw = sample["ariaValueNow"]
    if raw is None:
        if number is not None or accessible is not None:
            raise ValueError("Absent ariaValueNow requires both numeric fields to be null")
        return "absent"
    if not isinstance(raw, str):
        raise ValueError("ariaValueNow must be a string or null")
    parsed = _number(raw)
    if number != parsed:
        raise ValueError(f"valueNow {number!r} differs from parsed ariaValueNow {parsed!r}")
    expected = 0.0 if parsed is None else parsed
    if low is not None:
        expected = max(expected, low)
    if high is not None:
        expected = min(expected, high)
    if accessible != expected:
        raise ValueError(f"accessibleValueNow {accessible!r} differs from native value {expected!r}")
    if parsed is None:
        return "nonnumeric"
    if expected != parsed:
        return "clamped"
    return "zero" if parsed == 0 else "numeric"
