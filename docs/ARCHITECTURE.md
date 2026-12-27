# Architecture

Perception boundary -> Decision core (src/agent.py) -> Actuation
(MockTwin locally, Cyberwave PlaygroundTwin via SDK, live arm later).

Decision order is safety-first: unknown label rejects, hazard class
holds, low confidence holds, only then SORT with a 7-pose pick sequence.
Perception can be swapped (YOLO, trained waste model) without changing
safety rules. Actuation limits are independent of perception quality.
