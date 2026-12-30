"""Score focus transitions sampled by reference/focus_lines.cjs --motion."""
from focus_lines import run


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run(motion=True))
