import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

for _r in ("engine", "ingest", "automation", "web"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / _r))
import remotion_bridge


class RemotionBridgeTests(unittest.TestCase):
    def test_engine_check_is_an_explicit_node_call(self):
        with mock.patch.object(remotion_bridge, "find_node", return_value="node"), mock.patch(
            "remotion_bridge.subprocess.run"
        ) as run:
            remotion_bridge.check_engine()

        command = run.call_args.args[0]
        self.assertEqual(command[-1], "--check")
        self.assertEqual(run.call_args.kwargs["cwd"], remotion_bridge.ENGINE_ROOT)
        self.assertTrue(run.call_args.kwargs["check"])

    def test_bridge_calls_only_the_isolated_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            output = Path(tmp) / "result.mp4"
            manifest.write_text("{}", encoding="utf-8")
            with mock.patch.object(remotion_bridge, "find_node", return_value="node"), mock.patch(
                "remotion_bridge.subprocess.run"
            ) as run:
                result = remotion_bridge.render_manifest(manifest, output)

        self.assertEqual(result, output.resolve())
        command = run.call_args.args[0]
        self.assertEqual(command[0], "node")
        self.assertEqual(Path(command[1]), remotion_bridge.ENGINE_SCRIPT)
        self.assertIn("--manifest", command)
        self.assertIn("--out", command)
        self.assertEqual(run.call_args.kwargs["cwd"], remotion_bridge.ENGINE_ROOT)
        self.assertTrue(run.call_args.kwargs["check"])

    def test_missing_manifest_is_rejected_before_starting_node(self):
        with self.assertRaises(FileNotFoundError), mock.patch(
            "remotion_bridge.subprocess.run"
        ) as run:
            remotion_bridge.render_manifest("/definitely/missing.json", "/tmp/result.mp4")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
