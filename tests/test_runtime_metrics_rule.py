"""The design-for-diagnosis rule requires container workloads to export runtime memory metrics."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPIES = [
    ROOT / ".specfuse/rules/design-for-diagnosis.md",
    ROOT / "specfuse/loop/data/rules/design-for-diagnosis.md",
]
HEADING = "## A container workload exports its runtime's memory metrics"


def _section(text):
    start = text.index(HEADING)
    nxt = text.find("\n## ", start + 1)
    return text[start:] if nxt == -1 else text[start:nxt]


class RuntimeMetricsRuleTest(unittest.TestCase):
    def test_section_in_both_copies(self):
        for path in COPIES:
            with self.subTest(path=path.name, root=path.parent.parent.name):
                text = path.read_text()
                self.assertIn(HEADING, text)
                sec = _section(text)
                self.assertIn("resource-pressure", sec)
                self.assertIn("System.Runtime", sec)
                self.assertIn("MemoryPoolMXBean", sec)
                self.assertIn("process.memoryUsage()", sec)


if __name__ == "__main__":
    unittest.main()
