# Knowledge-to-Pixel Scene Grammar

## Map the lesson before selecting assets

| Knowledge action | Pixel-world expression | Typical assets and motion |
| --- | --- | --- |
| Define | One object activates and receives a short label | Robot idle frame, cyan indicator, one callout |
| Sequence | A task travels through stations in one direction | Conveyor, bridge, robot walk, directional path |
| Cause and effect | An input triggers an observable state change | Container, shell, safe-execute or timeout states |
| Compare | Two stable routes produce different outcomes | Dual keys, split paths, success vs damaged state |
| Decompose | A machine opens into named modules | Harness rack, container module, control tower |
| Feedback loop | Output returns and improves the next attempt | Dogfood conveyor, radar, repeated task token |
| Constraint | A gate blocks progress until a condition is met | Containment pod, shield, lock, permission key |
| Risk | A choice creates a visible failure or resource loss | Timeout, damaged robot, muted red alarm |
| Parallelism | One controller dispatches tasks to several stations | Control tower, multiple task tokens, ghost replay |
| Conclusion | The world reaches a stable upgraded state | Awakened state after review, completed bridge |

## Scene record

Each scene in `pixel-style-plan.json` must contain:

- `knowledge_action`: what the viewer learns now.
- `game_rule`: the causal rule made visible.
- `character_action`: one of stand, walk, operate, inspect, fail, recover, or unlock.
- `prop_ids`: canonical asset IDs, not guessed filenames.
- `root_motion`: where the character travels; frame animation never supplies root movement.
- `information_overlay`: one short headline plus optional label or arrow.
- `narration`: spoken explanation aligned to the visible state change.
- `success_evidence`: what remains understandable when narration is muted.

Every large structure must have a semantic job and a visible state. Do not use an empty dark rectangle as a door, machine, destination, or background placeholder. Label the structure, show what enters it, change its state when the character acts, and expose the resulting output. If removing the structure does not change the explanation, remove it from the scene.

## Default lesson loop

1. Show an obstacle or incomplete system immediately; do not hold a static establishing shot.
2. Let the robot attempt the naive path and expose a concrete failure.
3. Activate one capability or tool.
4. Demonstrate the changed outcome through motion and state.
5. Combine earlier capabilities into a harder system action.
6. Finish with a stable world state and one transferable conclusion.

Do not turn every topic into combat. Software architecture usually works better as routing, containment, factories, tools, queues, locks, and feedback systems.
