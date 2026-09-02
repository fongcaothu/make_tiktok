import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(ROOT / "files" / _r))
SPEC = importlib.util.spec_from_file_location(
    "webui_source_dedupe", ROOT / "files" / "web" / "webui.py")
WEBUI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WEBUI)


def shifted(raw, dx=0, dy=0, side=32, fill=127):
    out = bytearray([fill] * (side * side))
    for y in range(side):
        for x in range(side):
            xx, yy = x + dx, y + dy
            if 0 <= xx < side and 0 <= yy < side:
                out[yy * side + xx] = raw[y * side + x]
    return bytes(out)


class SourceDedupeTest(unittest.TestCase):
    def test_shifted_crop_is_duplicate(self):
        # Nhieu chi tiet doc/ngang de phep tuong quan khong an may nho nen tron.
        raw = bytes((x * 17 + y * 31 + (x * y) % 43) % 256
                    for y in range(32) for x in range(32))
        moved = shifted(raw, dy=4)
        a = (0, 0, 0, raw)
        b = ((1 << 20) - 1, (1 << 20) - 1, (1 << 20) - 1, moved)
        self.assertTrue(WEBUI.fingerprint_duplicate(b, [a]))

    def test_unrelated_detail_is_not_duplicate(self):
        a_raw = bytes((x * 19 + y * 7 + x * y) % 256
                      for y in range(32) for x in range(32))
        b_raw = bytes((x * 3 + y * 41 + (x + y) ** 2) % 256
                      for y in range(32) for x in range(32))
        a = (0, 0, 0, a_raw)
        b = ((1 << 20) - 1, (1 << 20) - 1, (1 << 20) - 1, b_raw)
        self.assertFalse(WEBUI.fingerprint_duplicate(b, [a]))


if __name__ == "__main__":
    unittest.main()
