"""Check model labels derived from agent launch arguments."""

import importlib.util
from pathlib import Path
import unittest


PLUGIN = Path(__file__).resolve().parents[1] / "home/.config/herdr/plugins-local/launch-model/launch_model.py"
spec = importlib.util.spec_from_file_location("launch_model", PLUGIN)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class LaunchModelTest(unittest.TestCase):
    def test_launch_arguments(self):
        cases = [
            (["codex", "--model", "X", "-c", 'model_reasoning_effort="high"'], ("X", "high")),
            (["claude", "--model=anthropic/X"], ("X", "")),
            (["codex"], ("", "")),
            (["codex", "--model", "model with spaces"], ("", "")),
        ]
        for argv, expected in cases:
            with self.subTest(argv=argv):
                self.assertEqual(module.launch_model(argv), expected)


if __name__ == "__main__":
    unittest.main()
