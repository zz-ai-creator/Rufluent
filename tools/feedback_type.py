"""Check MessageBar, Toast and three Spinner caption styles at time zero."""
from type_matrix import compare, pair_boxes


def boxes(elements):
    # Each toast has an outer clip, a grid and the title wrapper before its text.
    pairs = [("Group", "Sync"), ("Group", "Sync", 1),
             ("", "Connected", -2), ("", "Connected", -1),
             ("", "Files saved", -1), ("", "Just now", -1)]
    for label in ("Reading", "Loading", "Checking"):
        pairs.extend([("ProgressBar", label), ("", label)])
    return pair_boxes(elements, pairs)


def run():
    roles = (["fui-MessageBar", "fui-MessageBarBody", "fui-Toast", "fui-ToastTitle",
              "fui-ToastBody", "fui-ToastBody__subtitle"] + ["fui-Spinner", "fui-Label"] * 3)
    return compare("toast", "feedback-type", (692, 392), roles, boxes)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
