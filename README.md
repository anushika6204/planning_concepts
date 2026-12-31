# Planning Concepts in Code

A small, deterministic Python implementation of planning concepts: immutable steps,
dependency ordering, plan validation, and circular-dependency rejection.

## Requirements
- Python 3.11 or newer
- pytest

## Setup (Windows PowerShell)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run
```powershell
python src/planning_concepts.py
```

## Tests
```powershell
pytest tests/test_planning_concepts.py -q
```

## Design
Each `Step` has immutable `needs` (preconditions) and `gives` (effects).
`order_steps` builds a producer/dependency graph and uses `graphlib.TopologicalSorter`.
`validate` walks the proposed plan, accumulates facts, and reports every missing
precondition and unmet goal. Validation only inspects facts; it does not execute
steps. Cycles and facts with no producer are rejected with clear `ValueError`s.

The deployment example has five steps: write code, run tests, build an image,
deploy, and smoke-test. Input ordering is deliberately shuffled in tests using
fixed seeds to demonstrate deterministic dependency ordering.

## Limits and safety
- Maximum 100 steps per plan and 100 needs/gives facts per step.
- Step names must be unique; facts must be strings; costs cannot be negative.
- Unknown preconditions and duplicate fact producers are rejected.
- No `eval()` or `exec()` is used. No model output or step action is executed.
- The optional `cost` field is included as a simple step attribute; cheapest-path
  search is not implemented because the stretch task is optional.

## Example output
```text
ordered plan: ['write_code', 'run_tests', 'build_image', 'deploy', 'smoke_test']
problems: []
bad plan: ["deploy: missing ['image', 'tests_pass']", "write_code: missing ['requirements']", "goal not reached: ['verified']"]
```

## Reflection
A **goal** is the final condition the plan should make true. In this deployment
example, the goal is `verified`: the application has passed its post-deployment
smoke test. A **step** is one named unit of work, such as `build_image`. A
**precondition** (the step's `needs`) is a fact that must already be true before
the step can be considered valid; `build_image` needs `code`. An **effect** (the
step's `gives`) is a fact made true by completing the step; `build_image` gives
`image`. The planner uses these relationships to order the work and then checks
whether the resulting sequence can reach the goal from the starting facts.

One improvement would be to add an explicit `removes` field for effects that
make facts false, allowing the model to represent state changes as well as facts
that become true. That would require updating validation to remove facts at the
appropriate point.
