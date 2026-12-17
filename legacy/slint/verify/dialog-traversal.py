"""Compare React and native Slint dialog traversal on an isolated desktop."""
import json
from itertools import product
from subprocess import CalledProcessError
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'reference'))
from hidden_viewer import run_hidden

themes = ('Web Light', 'Web Dark', 'Teams Light', 'Teams Dark', 'Teams Light V21',
          'Teams Dark V21', 'Teams High Contrast', 'Studio', 'Studio Ocean')
if sys.argv[1:] not in ([], ['--replay']):
    raise SystemExit('Usage: python -I verify/dialog-traversal.py [--replay]')

def verify(index):
    folder = root / '.local' / f'dialog-scroll-traversal-{index}'
    cases = json.loads((folder / 'tests.json').read_text(encoding='utf8'))
    rows = json.loads((folder / 'results.json').read_text(encoding='utf8'))
    expected = set(product(('modal', 'alert', 'non-modal'), (False, True),
                           ((400, 420), (680, 280), (400, 300), (680, 360))))
    for case in cases:
        assert case['scheme'] == index
        expected.remove((case['mode'], case['rtl'], (case['width'], case['height'])))
        assert len(case['steps']) == 5
    assert not expected, expected
    assert len(rows) == 240
    for j, row in enumerate(rows):
        case_id, step_id = divmod(j % 120, 5)
        case = cases[case_id]
        step = case['steps'][step_id]
        assert row['i'] == case_id and row['backtab'] == (j >= 120)
        assert row['op'] == step['op'] and row['state'] == step['state']
        if row['actual'] != step['state']:
            raise AssertionError((themes[index], case['mode'], case['rtl'],
                                  case['width'], case['height'], row))
    return len(rows)


def main():
    total = 0
    for index, name in enumerate(themes):
        print(f'Checking {name}', flush=True)
        folder = root / '.local' / f'dialog-scroll-traversal-{index}'
        results = folder / 'results.json'
        previous = results.stat().st_mtime_ns if results.exists() else None
        try:
            run_hidden(shutil.which('node'), root / 'reference/dialog-scroll.cjs',
                       '--traversal', f'--theme={index}', *sys.argv[1:], timeout=270)
        except CalledProcessError:
            if results.exists() and results.stat().st_mtime_ns != previous:
                verify(index)
            raise
        assert results.stat().st_mtime_ns != previous
        total += verify(index)
        print(f'{name} passed, {total} cumulative comparisons', flush=True)


if __name__ == '__main__':
    main()
