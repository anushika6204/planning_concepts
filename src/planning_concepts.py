"""Topic 2: Planning concepts — model, order, and validate plans.

The planner checks a plan before execution. It never executes step actions or
model-generated code.
"""
from __future__ import annotations

from dataclasses import dataclass
from graphlib import TopologicalSorter, CycleError
from typing import Iterable

MAX_STEPS = 100
MAX_FACTS_PER_STEP = 100


@dataclass(frozen=True)
class Step:
    """A step with immutable preconditions (needs) and effects (gives)."""
    name: str
    needs: frozenset[str]
    gives: frozenset[str]
    cost: float = 1.0

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("step name must be a non-empty string")
        if not isinstance(self.needs, frozenset) or not isinstance(self.gives, frozenset):
            raise ValueError(f"{self.name}: needs and gives must be frozensets")
        if len(self.needs) > MAX_FACTS_PER_STEP or len(self.gives) > MAX_FACTS_PER_STEP:
            raise ValueError(f"{self.name}: fact limit ({MAX_FACTS_PER_STEP}) exceeded")
        if any(not isinstance(f, str) or not f.strip() for f in self.needs | self.gives):
            raise ValueError(f"{self.name}: facts must be non-empty strings")
        if not isinstance(self.cost, (int, float)) or isinstance(self.cost, bool) or self.cost < 0:
            raise ValueError(f"{self.name}: cost must be a non-negative number")


def _check_steps(steps: Iterable[Step]) -> list[Step]:
    items = list(steps)
    if not items:
        raise ValueError("plan must contain at least one step")
    if len(items) > MAX_STEPS:
        raise ValueError(f"step limit ({MAX_STEPS}) exceeded")
    if any(not isinstance(step, Step) for step in items):
        raise ValueError("all plan entries must be Step instances")
    names = [step.name for step in items]
    if len(names) != len(set(names)):
        raise ValueError("step names must be unique")
    return items


def order_steps(steps: list[Step], start: set[str]) -> list[Step]:
    """Return a deterministic dependency order; reject cycles and unknown needs."""
    items = _check_steps(steps)
    if not isinstance(start, set) or any(not isinstance(f, str) for f in start):
        raise ValueError("start must be a set of string facts")

    producers: dict[str, str] = {}
    for step in items:
        for fact in step.gives:
            if fact in producers:
                raise ValueError(f"fact {fact!r} has multiple producers")
            producers[fact] = step.name

    graph: dict[str, set[str]] = {}
    for step in items:
        missing_sources = step.needs - start - producers.keys()
        if missing_sources:
            raise ValueError(f"{step.name}: no producer for required facts {sorted(missing_sources)}")
        graph[step.name] = {
            producers[fact] for fact in step.needs
            if fact not in start and fact in producers
        }

    # Sort graph nodes and dependency names so independent steps have a
    # stable order even when the caller supplies a shuffled list.
    stable_graph = {
        name: set(sorted(graph[name]))
        for name in sorted(graph)
    }
    try:
        ordered_names = list(TopologicalSorter(stable_graph).static_order())
    except CycleError as exc:
        cycle = exc.args[1] if len(exc.args) > 1 else "unknown cycle"
        raise ValueError(f"circular plan: {cycle}") from None

    by_name = {step.name: step for step in items}
    return [by_name[name] for name in ordered_names]


def validate(plan: list[Step], start: set[str], goal: set[str]) -> list[str]:
    """Check all preconditions and the goal without executing any actions."""
    items = _check_steps(plan)
    if not isinstance(start, set) or not isinstance(goal, set):
        raise ValueError("start and goal must be sets")
    if any(not isinstance(f, str) for f in start | goal):
        raise ValueError("start and goal facts must be strings")

    facts = set(start)
    problems: list[str] = []
    for step in items:
        missing = step.needs - facts
        if missing:
            problems.append(f"{step.name}: missing {sorted(missing)}")
        facts.update(step.gives)
    unmet = goal - facts
    if unmet:
        problems.append(f"goal not reached: {sorted(unmet)}")
    return problems


def example_steps() -> list[Step]:
    """Five-step deployment example used by the CLI and tests."""
    return [
        Step("write_code", frozenset({"requirements"}), frozenset({"code"})),
        Step("run_tests", frozenset({"code"}), frozenset({"tests_pass"})),
        Step("build_image", frozenset({"code"}), frozenset({"image"})),
        Step("deploy", frozenset({"tests_pass", "image"}), frozenset({"live"})),
        Step("smoke_test", frozenset({"live"}), frozenset({"verified"})),
    ]


def main() -> None:
    steps = example_steps()
    start = {"requirements"}
    goal = {"verified"}
    plan = order_steps(steps, start)
    print("ordered plan:", [step.name for step in plan])
    print("problems:", validate(plan, start, goal))
    print("bad plan:", validate([steps[3], steps[0]], start, goal))


if __name__ == "__main__":
    main()
