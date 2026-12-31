import random
import pytest

from src.planning_concepts import (
    MAX_STEPS, Step, example_steps, order_steps, validate
)


def test_valid_plan_reaches_goal():
    steps = example_steps()
    start = {"requirements"}
    plan = order_steps(steps, start)
    assert validate(plan, start, {"verified"}) == []


def test_shuffled_input_still_orders_dependencies():
    steps = example_steps()
    expected_names = [s.name for s in order_steps(steps, {"requirements"})]
    for seed in range(10):
        shuffled = steps.copy()
        random.Random(seed).shuffle(shuffled)
        ordered = order_steps(shuffled, {"requirements"})
        assert [s.name for s in ordered] == expected_names
        assert validate(ordered, {"requirements"}, {"verified"}) == []


def test_validate_reports_each_missing_precondition_and_unmet_goal():
    plan = [
        Step("first", frozenset({"not_ready"}), frozenset({"partial"})),
        Step("second", frozenset({"also_missing"}), frozenset()),
    ]
    problems = validate(plan, set(), {"final"})
    assert problems == [
        "first: missing ['not_ready']",
        "second: missing ['also_missing']",
        "goal not reached: ['final']",
    ]


def test_circular_plan_raises_named_cycle_error():
    steps = [
        Step("alpha", frozenset({"b"}), frozenset({"a"})),
        Step("beta", frozenset({"a"}), frozenset({"b"})),
    ]
    with pytest.raises(ValueError, match="circular plan"):
        order_steps(steps, set())


def test_unknown_precondition_is_rejected():
    steps = [Step("deploy", frozenset({"image"}), frozenset({"live"}))]
    with pytest.raises(ValueError, match="no producer"):
        order_steps(steps, set())


def test_duplicate_step_names_are_rejected():
    steps = [
        Step("same", frozenset(), frozenset({"a"})),
        Step("same", frozenset(), frozenset({"b"})),
    ]
    with pytest.raises(ValueError, match="unique"):
        order_steps(steps, set())


def test_step_limit_is_enforced():
    steps = [
        Step(f"s{i}", frozenset(), frozenset({f"f{i}"}))
        for i in range(MAX_STEPS + 1)
    ]
    with pytest.raises(ValueError, match="step limit"):
        order_steps(steps, set())


def test_step_input_validation():
    with pytest.raises(ValueError, match="frozensets"):
        Step("bad", {"x"}, frozenset({"y"}))
