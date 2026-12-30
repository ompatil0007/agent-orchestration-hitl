import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from agent import Orchestrator, safe_calculate

class TestAgent(unittest.TestCase):
    def test_calculate_and_lookup(self):
        s = Orchestrator().run("calculate 12*8 and lookup replica")
        self.assertEqual(s.status, "done"); self.assertIn("96", s.result)
    def test_risky_blocked_by_default(self):
        s = Orchestrator().run("delete old-report")
        self.assertEqual(s.status, "rejected")
    def test_risky_allowed_with_approval(self):
        s = Orchestrator(approve=lambda a: True).run("send hello team")
        self.assertEqual(s.status, "done"); self.assertIn("sent", s.result)
    def test_memory_and_persistence(self):
        orch = Orchestrator()
        s = orch.run("remember city=Pune")
        self.assertEqual(s.memory["city"], "Pune")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "state.json"; orch.save(s, p)
            self.assertEqual(orch.load(p).memory["city"], "Pune")
    def test_safe_calculate_rejects_code(self):
        with self.assertRaises(Exception):
            safe_calculate("__import__('os').system('id')")
    def test_trace_recorded(self):
        s = Orchestrator().run("calculate 2+2")
        self.assertTrue(any(e["event"] == "tool_ok" for e in s.trace))

if __name__ == "__main__":
    unittest.main()
