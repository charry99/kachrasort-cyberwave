"""Drive a Cyberwave SO-101 digital twin with the KachraSort agent.

Free path only: cw.affect("playground") is Cyberwave's free kinematic
simulation (no cloud instance, no credits). "simulation" (MuJoCo) is
billable and is never selected here. No API key in code: set
CYBERWAVE_API_KEY in your environment (Profile -> Access in Cyberwave).

Without a key, --dry-run exercises the exact same decision loop against
a recording mock twin, so judges can verify behaviour offline.

Docs: https://docs.cyberwave.com/overview/first-ai-loop
      https://docs.cyberwave.com/overview/features/simulation
"""
from __future__ import annotations
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from agent import DEMO_SHIFT, MockTwin, run_cell

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="mock twin, no network, no key")
    ap.add_argument("--pause", type=float, default=0.6, help="seconds between poses (live sim)")
    args = ap.parse_args()

    if args.dry_run or not os.environ.get("CYBERWAVE_API_KEY"):
        if not args.dry_run:
            print("CYBERWAVE_API_KEY not set. Running dry-run mock instead. "
                  "Set the key to drive the Playground twin.")
        report = run_cell(DEMO_SHIFT, MockTwin())
        print(json.dumps({k: v for k, v in report.items() if k != "results"}, indent=2))
        for r in report["results"]:
            print(f"  {r['action']:15} {r['label']:16} -> {r['bin_name'] or '-'}")
        return 0

    from cyberwave import Cyberwave  # pip install cyberwave
    cw = Cyberwave()                  # reads CYBERWAVE_API_KEY
    cw.affect("playground")           # FREE kinematic sim, never billable MuJoCo
    arm = cw.twin("the-robot-studio/so101")
    arm.policy.ensure_attached()      # one controller drives the twin: this script

    class PlaygroundTwin:
        def set_joints(self, pose, degrees=True):
            arm.set_joints(pose, degrees=degrees)
            time.sleep(args.pause)

    print("Open the environment link printed by the SDK, enable Simulate > Playground,")
    print("then watch the SO-101 sort the demo shift. Hazard + low-confidence items")
    print("are held for a human by the safety gate and never picked autonomously.")
    report = run_cell(DEMO_SHIFT, PlaygroundTwin())
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
