"""Capture or replay focus restoration across dialogs, drawers and avatar popovers."""
from context_suite import Scenario, run_suite


def main():
    cases = {}
    for name, script, flags in (
        ("control", "dialog_control", ["--trailing"]),
        ("dialog", "dialogs", []),
        ("alert", "dialogs", ["--alert"]),
        ("drawer", "overlay_drawers", []),
        ("drawer-reverse", "overlay_drawers", ["--reverse"]),
        ("avatar", "avatar_overflow", []),
    ):
        cases[name] = Scenario(script, script, tuple(flags), tuple(flags))
    for mode in ("initial", "reverse", "controlled"):
        cases[f"avatar-{mode}"] = Scenario(
            "avatar_overflow", "avatar_overflow", ("--behavior", f"--{mode}"), (mode,)
        )
    return run_suite("dismissal", __doc__, cases)


if __name__ == "__main__":
    raise SystemExit(main())
