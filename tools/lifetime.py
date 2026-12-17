"""Verify Field identity and accessible references within one uninterrupted trace."""


def dynamic_issues(rows, reference, actions):
    expected = ["rest", "Feedback", "Mount", "Mount", "Feedback", "Mount", "Mount"]
    if [r["action"] for r in reference] != expected or [r["action"] for r in rows] != expected:
        raise ValueError("Incomplete Field lifecycle")
    if [r["visible"] for r in reference] != [True, True, False, True, True, False, True]:
        raise ValueError("Unexpected Field visibility")
    issues = []
    seen = set()
    descriptions = set()
    active = None
    previous_ref = None
    mounted_ids = set()
    expected_steps = []
    for i, (row, ref) in enumerate(zip(rows, reference, strict=True)):
        if i:
            expected_steps.append("click")
        if row["step"] != len(expected_steps) or not row["ok"]:
            raise ValueError("Missing continuous Field inspection")
        expected_steps.append("inspect" if ref["visible"] else "assertHidden")
        if not ref["visible"]:
            active = previous_ref = None
            continue
        if previous_ref is None:
            if not ref["id"] or ref["id"] in mounted_ids:
                raise ValueError("React reused a mounted Field ID")
            mounted_ids.add(ref["id"])
        elif ref["id"] != previous_ref:
            raise ValueError("React changed an active Field ID")
        previous_ref = ref["id"]
        sem = row["semantics"]
        uid = sem["elementId"]
        if not uid or (active is None and uid in seen) or (active is not None and uid != active):
            issues.append(["dynamic", i, "ID lifetime"])
        active = uid
        seen.add(uid)
        for prop in ("required", "invalid", "description"):
            value = sem[prop] if prop != "description" else sem[prop] or ""
            if value != ref[prop]:
                issues.append(["dynamic", i, prop, ref[prop], value])
        ids = (sem["describedBy"] or "").split()
        if ref["description"]:
            if len(ids) != 2 or len(set(ids)) != 2 or descriptions.intersection(ids):
                issues.append(["dynamic", i, "description identity"])
            descriptions.update(ids)
        elif ids:
            issues.append(["dynamic", i, "stale description"])
    if actions != expected_steps:
        raise ValueError("Unexpected continuous Field actions")
    return issues
