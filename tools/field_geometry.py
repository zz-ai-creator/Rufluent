def field_box(nodes, index):
    """Locate the closest enclosing surface with a distinct content box."""
    editor = nodes[index]["bounds"]
    for node in reversed(nodes[:index]):
        rect = node["bounds"]
        if node["type"] == "div" and all(
            rect[axis] < editor[axis] and
            rect[axis] + rect[size] > editor[axis] + editor[size]
            for axis, size in (("x", "width"), ("y", "height"))
        ):
            return rect
    raise ValueError("Missing input outline")
