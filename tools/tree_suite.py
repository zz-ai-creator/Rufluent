"""Capture or replay the twelve Tree fixtures against the same React reference files."""
from context_suite import Scenario, run_suite


def tree_cases():
    cases = {}
    for name in (
        "medium", "small", "controlled", "multiple", "single", "locked",
        "flat", "flat-small", "persona", "persona-small",
    ):
        flags = (f"--{name}",)
        cases[name] = Scenario("tree", "trees", flags, flags)
    cases["reset"] = Scenario("tree-reset", "trees", native_flags=("--reset",))
    cases["shared"] = Scenario("tree-reset", "trees", ("--shared",), ("--shared",))
    return cases


if __name__ == "__main__":
    raise SystemExit(run_suite("tree", __doc__, tree_cases(), allow_git=True))
