"""Compare the gap and padding of noninteractive tag rows and wrapped picker groups."""
from spacing_matrix import verify


NAMES = ["tags-extra-small", "tags-small", "tags-medium", "picker-medium", "picker-large", "picker-extra-large"]


def parts(nodes):
    groups = [node for node in nodes if node["label"] in NAMES]
    assert len(groups) == len(NAMES) and {node["label"] for node in groups} == set(NAMES)
    return {node["label"]: node for node in groups}


if __name__ == "__main__":
    verify("tag-picker", "tag-group-spacing", "examples/tag-picker/src/GroupSpacing.rv", (612, 488), NAMES, parts)
