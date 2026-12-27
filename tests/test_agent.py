import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from agent import Detection, MockTwin, decide, run_cell, DEMO_SHIFT, aim_degrees

class TestKachraSort(unittest.TestCase):
    def test_known_item_sorts_to_right_bin(self):
        d = decide(Detection("plastic_bottle", 0.91, 0.68))
        self.assertEqual(d.action, "SORT"); self.assertIn("Plastic", d.bin_name)
        self.assertEqual(len(d.poses), 7)
        self.assertEqual([p["step"] for p in d.poses],
                         ["aim","reach","close","lift","turn","open","home"])
    def test_hazard_never_autonomous_even_at_full_confidence(self):
        for label in ("battery","medicine","syringe","e_waste"):
            d = decide(Detection(label, 1.0, 0.5))
            self.assertEqual(d.action, "HUMAN_REVIEW"); self.assertEqual(d.poses, [])
    def test_low_confidence_defers(self):
        self.assertEqual(decide(Detection("plastic_bag", 0.51, 0.3)).action, "HUMAN_REVIEW")
        self.assertEqual(decide(Detection("plastic_bag", 0.62, 0.3)).action, "SORT")
    def test_unknown_rejected_arm_stays_home(self):
        d = decide(Detection("mystery_object", 0.99, 0.5))
        self.assertEqual(d.action, "REJECT_UNKNOWN"); self.assertEqual(d.poses, [])
    def test_aim_calibration_edges_and_centre(self):
        self.assertEqual(aim_degrees(Detection("tin_can", .9, 0.0)), -45.0)
        self.assertEqual(aim_degrees(Detection("tin_can", .9, 0.5)), 0.0)
        self.assertEqual(aim_degrees(Detection("tin_can", .9, 1.0)), 45.0)
        self.assertEqual(aim_degrees(Detection("tin_can", .9, 5.0)), 45.0)  # clamped
    def test_glass_gets_gentle_grip(self):
        glass = decide(Detection("glass_bottle", 0.9, 0.4))
        tin = decide(Detection("tin_can", 0.9, 0.4))
        g = [p for p in glass.poses if p["step"]=="close"][0]["joints"]["gripper"]
        t = [p for p in tin.poses if p["step"]=="close"][0]["joints"]["gripper"]
        self.assertGreater(g, t)
    def test_demo_shift_counts_and_commands(self):
        twin = MockTwin(); r = run_cell(DEMO_SHIFT, twin)
        self.assertEqual(r["items_seen"], 10)
        self.assertEqual(r["sorted"], 7)
        self.assertEqual(r["human_review"], 2)
        self.assertEqual(r["rejected_unknown"], 1)
        self.assertEqual(r["joint_commands_sent"], 49)  # 7 sorts x 7 poses
        self.assertEqual(len(twin.commands), 49)
    def test_empty_shift(self):
        r = run_cell([]); self.assertEqual(r["autonomous_rate"], 0.0)

if __name__ == "__main__":
    unittest.main()
