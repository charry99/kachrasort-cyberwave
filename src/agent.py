"""KachraSort agent: perceive -> decide -> act, with a hard safety gate.

Pure stdlib. The same decision core drives the local simulator, the
dashboard demo, and (via cyberwave_adapter.py) a Cyberwave SO-101 twin
in the free Playground runtime.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
import math

# Waste classes an Indian municipal sorting cell actually sees.
BINS = {
    "organic":  {"bin": "GREEN  · Wet / Organic",   "angle": -52},
    "plastic":  {"bin": "BLUE   · Dry / Plastic",   "angle": -18},
    "paper":    {"bin": "BLUE   · Dry / Paper",     "angle":  14},
    "metal":    {"bin": "GREY   · Dry / Metal",     "angle":  46},
    "glass":    {"bin": "AMBER  · Fragile / Glass", "angle":  72},
    "hazard":   {"bin": "RED    · Hazard / E-waste","angle": -78},
}
HAZARD_LABELS = {"battery", "medicine", "chemical_bottle", "e_waste", "syringe"}
LABEL_TO_CLASS = {
    "banana_peel": "organic", "food_scrap": "organic", "leaf": "organic",
    "plastic_bottle": "plastic", "plastic_bag": "plastic", "wrapper": "plastic",
    "newspaper": "paper", "cardboard": "paper", "carton": "paper",
    "tin_can": "metal", "foil": "metal",
    "glass_bottle": "glass", "jar": "glass",
    "battery": "hazard", "medicine": "hazard", "chemical_bottle": "hazard",
    "e_waste": "hazard", "syringe": "hazard",
}
CONFIDENCE_FLOOR = 0.62      # below this, a human decides
AIM_RANGE_DEG = 45.0         # frame edge -> arm aim, per Cyberwave first-AI-loop calibration

@dataclass
class Detection:
    label: str
    confidence: float
    x_center: float          # 0..1 across camera frame
    frame_width: float = 1.0
    fragile: bool = False

@dataclass
class Decision:
    label: str
    waste_class: str | None
    action: str              # SORT | HUMAN_REVIEW | REJECT_UNKNOWN
    bin_name: str | None
    aim_deg: float
    reason: str
    poses: list = field(default_factory=list)

def aim_degrees(det: Detection) -> float:
    """Pixels-to-angle calibration from Cyberwave's first AI loop guide."""
    frac = det.x_center / det.frame_width if det.frame_width else 0.5
    return round(max(-1.0, min(1.0, (frac - 0.5) * 2)) * AIM_RANGE_DEG, 2)

def pick_sequence(aim: float, bin_angle: float, fragile: bool) -> list[dict]:
    """Aim -> reach -> close -> lift -> turn -> open -> home.
    Fragile items get a slower lift and a wider, gentler grip."""
    grip = 18 if fragile else 8
    lift = 38 if fragile else 55
    return [
        {"step": "aim",   "joints": {"shoulder_pan": aim, "shoulder_lift": 20, "elbow_flex": -35, "gripper": 42}},
        {"step": "reach", "joints": {"shoulder_pan": aim, "shoulder_lift": 42, "elbow_flex": -58, "gripper": 42}},
        {"step": "close", "joints": {"shoulder_pan": aim, "shoulder_lift": 42, "elbow_flex": -58, "gripper": grip}},
        {"step": "lift",  "joints": {"shoulder_pan": aim, "shoulder_lift": lift, "elbow_flex": -40, "gripper": grip}},
        {"step": "turn",  "joints": {"shoulder_pan": bin_angle, "shoulder_lift": lift, "elbow_flex": -40, "gripper": grip}},
        {"step": "open",  "joints": {"shoulder_pan": bin_angle, "shoulder_lift": 30, "elbow_flex": -45, "gripper": 42}},
        {"step": "home",  "joints": {"shoulder_pan": 0, "shoulder_lift": 15, "elbow_flex": -25, "gripper": 42}},
    ]

def decide(det: Detection) -> Decision:
    aim = aim_degrees(det)
    cls = LABEL_TO_CLASS.get(det.label)
    if cls is None:
        return Decision(det.label, None, "REJECT_UNKNOWN", None, aim,
                        "Unknown label. Arm stays home, item flagged for a human.")
    if det.label in HAZARD_LABELS or cls == "hazard":
        return Decision(det.label, cls, "HUMAN_REVIEW", BINS[cls]["bin"], aim,
                        "Hazard class. Safety gate: no autonomous pick, human approves first.")
    if not (0.0 <= det.confidence <= 1.0) or det.confidence < CONFIDENCE_FLOOR:
        return Decision(det.label, cls, "HUMAN_REVIEW", BINS[cls]["bin"], aim,
                        f"Confidence {det.confidence:.2f} below floor {CONFIDENCE_FLOOR}. Human decides.")
    fragile = det.fragile or cls == "glass"
    return Decision(det.label, cls, "SORT", BINS[cls]["bin"], aim,
                    f"{det.label} -> {cls} at {det.confidence:.0%} confidence.",
                    pick_sequence(aim, BINS[cls]["angle"], fragile))

class MockTwin:
    """Records joint commands so the full loop is testable with no API key."""
    def __init__(self): self.commands = []
    def set_joints(self, pose, degrees=True):
        self.commands.append({"pose": dict(pose), "degrees": degrees})

def run_cell(detections, twin=None):
    """One unattended shift: decide each item, act only on SORT."""
    twin = twin or MockTwin()
    results, counts = [], {}
    for det in detections:
        d = decide(det)
        if d.action == "SORT":
            for p in d.poses:
                twin.set_joints(p["joints"], degrees=True)
            counts[d.waste_class] = counts.get(d.waste_class, 0) + 1
        results.append(asdict(d))
    sorted_n = sum(counts.values())
    return {
        "items_seen": len(detections),
        "sorted": sorted_n,
        "human_review": sum(1 for r in results if r["action"] == "HUMAN_REVIEW"),
        "rejected_unknown": sum(1 for r in results if r["action"] == "REJECT_UNKNOWN"),
        "by_class": counts,
        "autonomous_rate": round(sorted_n / len(detections), 3) if detections else 0.0,
        "joint_commands_sent": len(twin.commands),
        "results": results,
    }

DEMO_SHIFT = [
    Detection("banana_peel", 0.94, 0.22), Detection("plastic_bottle", 0.91, 0.68),
    Detection("newspaper", 0.88, 0.45), Detection("tin_can", 0.86, 0.81),
    Detection("glass_bottle", 0.9, 0.35, fragile=True),
    Detection("battery", 0.97, 0.55),                 # hazard -> human gate
    Detection("plastic_bag", 0.51, 0.3),              # low confidence -> human
    Detection("cardboard", 0.93, 0.6), Detection("food_scrap", 0.89, 0.18),
    Detection("mystery_object", 0.99, 0.5),           # unknown -> reject
]

if __name__ == "__main__":
    import json
    print(json.dumps(run_cell(DEMO_SHIFT), indent=2))
