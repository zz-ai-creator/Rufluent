from pathlib import Path
root=Path(__file__).resolve().parents[1]/'.local/encoding'
sample='夜航 ひかり 안녕 😀'
assert (root/'node.txt').read_text(encoding='utf-8')==sample
try:
    (root/'截断.txt').read_text(encoding='utf-8')
except UnicodeDecodeError:
    pass
else:
    raise AssertionError('Invalid UTF-8 accepted')
(root/'python.txt').write_text(sample,encoding='utf-8')
