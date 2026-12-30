"""Run the blurred box-shadow subset with the complete overlay scoring rules."""
from overlay_type import run

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run(shadows=True))
