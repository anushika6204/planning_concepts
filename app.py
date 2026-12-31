"""Interactive browser interface for the planning concepts assessment."""
import streamlit as st

from src.planning_concepts import Step, example_steps, order_steps, validate

st.set_page_config(page_title="Planning Concepts Lab", page_icon="🧭", layout="wide")
st.title("🧭 Planning Concepts Lab")
st.caption("Build a fact-based plan, order dependencies, and validate whether it reaches your goal.")

with st.sidebar:
    st.header("How to use")
    st.markdown(
        "1. Edit the steps in the editor.\n"
        "2. Enter the facts that are true initially.\n"
        "3. Enter the goal facts.\n"
        "4. Click **Analyze plan**."
    )
    st.info("This tool validates plans only. It does not execute step actions or generated code.")

def facts_csv(value: str) -> set[str]:
    return {part.strip() for part in value.split(",") if part.strip()}

def parse_steps(raw: str) -> list[Step]:
    steps = []
    for line_no, line in enumerate(raw.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 3:
            raise ValueError(f"Line {line_no}: use name | needs (comma-separated) | gives (comma-separated)")
        name, needs, gives = parts
        steps.append(Step(name, frozenset(facts_csv(needs)), frozenset(facts_csv(gives))))
    return steps

sample = """write_code | requirements | code
run_tests | code | tests_pass
build_image | code | image
deploy | tests_pass, image | live
smoke_test | live | verified"""

if "step_text" not in st.session_state:
    st.session_state.step_text = sample

left, right = st.columns([1.2, 1])
with left:
    st.subheader("1. Define your steps")
    st.caption("One step per line: step_name | required facts | produced facts")
    step_text = st.text_area("Step definitions", key="step_text", height=245)
    if st.button("Load five-step deployment example"):
        st.session_state.step_text = sample
        st.rerun()

with right:
    st.subheader("2. Starting facts and goal")
    start_text = st.text_input("Facts true at the start", value="requirements", help="Separate facts with commas.")
    goal_text = st.text_input("Goal facts", value="verified", help="Separate facts with commas.")
    st.markdown("**Example dependency flow**")
    st.code("requirements → write_code → code\ncode → run_tests → tests_pass\ncode → build_image → image\ntests_pass + image → deploy → live\nlive → smoke_test → verified", language="text")

st.divider()
if st.button("Analyze plan", type="primary", use_container_width=True):
    try:
        steps = parse_steps(step_text)
        start = facts_csv(start_text)
        goal = facts_csv(goal_text)
        ordered = order_steps(steps, start)
        problems = validate(ordered, start, goal)

        st.subheader("3. Planning results")
        c1, c2, c3 = st.columns(3)
        c1.metric("Steps", len(ordered))
        c2.metric("Starting facts", len(start))
        c3.metric("Goal facts", len(goal))

        st.markdown("**Dependency-safe order**")
        for index, step in enumerate(ordered, start=1):
            needs = ", ".join(sorted(step.needs)) or "None"
            gives = ", ".join(sorted(step.gives)) or "None"
            st.write(f"{index}. **{step.name}**")
            st.caption(f"Needs: {needs}  ·  Gives: {gives}")

        if problems:
            st.error("The plan needs attention.")
            for problem in problems:
                st.write(f"- {problem}")
        else:
            st.success("Valid plan — all preconditions are satisfied and the goal is reached.")
    except (ValueError, TypeError) as exc:
        st.error(f"Cannot analyze this plan: {exc}")

st.divider()
st.caption("Powered by Python graphlib.TopologicalSorter · Deterministic ordering · Pre-run validation")
