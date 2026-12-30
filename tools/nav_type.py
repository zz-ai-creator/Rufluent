"""Compare navigation, menu text slots and four collapsed accordion header sizes."""
from type_matrix import compare, pair_boxes


def boxes(elements):
    pairs = [("", "Workspace", -1), ("Button", "Calendar"),
             ("Button", "Home"), ("Link", "Files"),
             ("MenuItem", "Share Send a copy Ctrl+S"), ("", "Send a copy"),
             ("", "Ctrl+S"), ("MenuItem", "Rename")]
    pairs.extend(("Button", name) for name in ("Account", "Notifications", "News", "Tasks"))
    return pair_boxes(elements, pairs)


def run():
    roles = (["fui-AppItemStatic", "fui-AppItem", "fui-NavItem", "fui-NavItem",
              "fui-MenuItem", "fui-MenuItem__subText", "fui-MenuItem__secondaryContent",
              "fui-MenuItem"] + ["fui-AccordionHeader__button"] * 4)
    return compare("nav", "nav-type", (692, 508), roles, boxes)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
