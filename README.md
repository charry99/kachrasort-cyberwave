# KachraSort — Physical AI waste-sorting cell

**Cyberwave Builders Program · Cohort 3 · Simulation Track**
Deadline: 31 December 2026, 23:59 IST

A camera perceives each waste item, an agent decides its stream, and an
SO-101 arm twin on Cyberwave acts. Hazard items and low-confidence
detections are never picked autonomously. A hard safety gate holds them
for a human. Unknown labels are rejected and the arm stays home.

Perceive -> decide -> act, with refusal built in.

## Why this problem

Indian cities segregate wet, dry, and hazardous waste, but mixed waste
still reaches sorting lines, where batteries, medicine, and e-waste put
workers at risk. KachraSort automates the safe majority and escalates
exactly the items a person should judge.

## How it uses Cyberwave (three lines for judges)

1. The SO-101 digital twin (`the-robot-studio/so101`) is driven through
   the Cyberwave Python SDK in the free Playground runtime:
   `cw.affect("playground")`, `cw.twin(...)`, `arm.policy.ensure_attached()`,
   then `arm.set_joints(pose, degrees=True)` per pick step.
2. Aim calibration follows Cyberwave's first-AI-loop guide: the detection
   centre in the camera frame maps to a shoulder angle, the class picks
   the bin.
3. The same decision core runs offline against a recording mock twin, so
   behaviour is testable with no key and no credits. Changing one line
   to `cw.affect("live")` is the documented path to a real arm.

Docs used: https://docs.cyberwave.com/overview/first-ai-loop ·
https://docs.cyberwave.com/overview/features/simulation ·
https://docs.cyberwave.com/overview/starter-kit-builders

## Run it (free, no key)

```bash
python3 src/agent.py                      # decision report for a 10-item shift
python3 src/cyberwave_adapter.py --dry-run
python3 -m unittest discover -s tests -v  # 8 tests
open dashboard.html                       # animated sorting cell
```

## Run it on the Cyberwave twin (free Playground)

```bash
pip install cyberwave
export CYBERWAVE_API_KEY=...   # Cyberwave dashboard -> Profile -> Access
python3 src/cyberwave_adapter.py
```

Open the environment link the SDK prints, enable Simulate -> Playground,
and watch the arm sort. Playground is the free kinematic runtime.
MuJoCo (`affect("simulation")`) is billable and is never selected here.

## Measured demo shift (local, deterministic)

10 items seen · 7 sorted autonomously · 2 held for a human
(battery hazard gate, 51% plastic bag) · 1 unknown rejected ·
49 joint commands (7 sorts x 7 poses) · 70% autonomous rate.

These are local simulation results on labelled synthetic detections,
not field accuracy. Perception is an input boundary: swap in YOLO
classes (`cup`, `bottle`, ...) or a trained waste model without
touching the decision core.

## Safety design

- Hazard class (battery, medicine, chemical, e-waste, syringe):
  human review at any confidence, including 100%.
- Confidence below 0.62: human decides.
- Unknown label: rejected, no motion.
- Glass/fragile: wider, gentler grip and slower lift.
- Actuation limits live in the decision core, independent of perception.

## Layout

- `src/agent.py` — decision core, pick sequences, mock twin (stdlib only)
- `src/cyberwave_adapter.py` — Cyberwave SDK twin driver + dry-run
- `dashboard.html` — premium animated cell, same logic, zero dependencies
- `tests/test_agent.py` — safety-gate and calibration tests
- `docs/` — demo script, submission draft, architecture notes
- `demo/` — rendered demo video and poster

## Honest limits

Simulation only. No physical robot was used, no Cyberwave credits were
spent, and perception accuracy on real waste is unmeasured. Next steps:
YOLO waste classes, hand-eye calibration, MuJoCo contact physics, then
a supervised live SO-101 trial.
