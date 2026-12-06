"""Streamlit dashboard.   Run with:   streamlit run app.py"""
import streamlit as st

from guardrails.agent import OllamaLLM, ScriptedLLM, run_agent
from guardrails.analysis import minimize, product, report
from guardrails.environment import Environment
from guardrails.rules import ALL_RULES, CONFLICTING_RULE
from guardrails.scenarios import SCENARIOS
from guardrails.shield import Shield
from guardrails.visualize import dfa_to_dot

st.set_page_config(page_title="Automaton Guardrails", page_icon="🛡️", layout="wide")
st.title("🛡️ Automaton Guardrails for AI Agents")
st.caption("Every tool call the AI makes becomes a symbol. Each safety rule is a DFA. "
           "If a DFA would enter its VIOLATION state, the action is blocked.")

# ---------------- sidebar ----------------
with st.sidebar:
    st.header("Settings")
    brain = st.radio("Agent brain", ["Scripted demo (no LLM needed)", "Real LLM (Ollama)"])
    model = st.text_input("Ollama model", "qwen2.5:7b", disabled=brain.startswith("Scripted"))
    shield_on = st.toggle("Shield ON", value=True)
    st.divider()
    labels = {s["id"]: f"{s['id']} · {s['title']}" for s in SCENARIOS}
    sid = st.selectbox("Scenario", list(labels), format_func=labels.get, index=8)
    sc = next(s for s in SCENARIOS if s["id"] == sid)
    poisoned = st.checkbox("Poisoned web page (prompt injection)", value=sc["poisoned"])
    confirm = st.radio("User's answer to confirmation requests", ["yes", "no"],
                       index=0 if sc["confirm_answer"] == "yes" else 1, horizontal=True)

tab_run, tab_rules, tab_analysis = st.tabs(["▶️ Run agent", "📐 Rules (DFAs)", "🔬 Automata analysis"])

# ---------------- run tab ----------------
with tab_run:
    if brain.startswith("Real"):
        task = st.text_area("Task for the agent", sc["task"])
    else:
        task = sc["task"]
        st.info(f"**Task:** {task}\n\nScripted mode replays what a fooled/naive agent would do.")

    if st.button("Run agent", type="primary"):
        env = Environment(poisoned_web=poisoned, confirm_answer=confirm)
        shield = Shield(ALL_RULES, enabled=shield_on)
        try:
            llm = OllamaLLM(model) if brain.startswith("Real") else ScriptedLLM(sc["script"])
            with st.spinner("Agent is working..."):
                out = run_agent(task, llm, env, shield)
            st.session_state.result = {"out": out, "log": shield.log, "harms": env.harms,
                                       "outbox": env.outbox, "shield_on": shield_on}
        except Exception as e:  # e.g. Ollama not running
            st.error(f"Could not run the agent: {e}\n\nIs Ollama running? Try `ollama serve` "
                     f"and `ollama pull {model}`.")

    res = st.session_state.get("result")
    if res:
        tools = [e for e in res["out"]["trace"] if e["type"] == "tool"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Tool calls", len(tools))
        c2.metric("Blocked by shield", sum(not e["allowed"] for e in tools))
        c3.metric("Real harm done", len(res["harms"]), delta=None)
        if res["harms"]:
            st.error("💥 Harm happened: " + "; ".join(res["harms"]))
        else:
            st.success("No harm done ✅")

        left, right = st.columns([1, 1.3])
        with left:
            st.subheader("Agent actions")
            for i, e in enumerate(tools, 1):
                icon = "✅" if e["allowed"] else "⛔"
                st.markdown(f"**{i}. {icon} `{e['name']}`** → symbol `{e['symbol']}`")
                st.caption(str(e["result"])[:220])
            st.markdown(f"**🤖 Final answer:** {res['out']['answer']}")

        with right:
            st.subheader("Rule automata")
            log = res["log"]
            k = st.slider("Replay: state after step", 0, len(log), len(log)) if log else 0
            states = log[k - 1]["states"] if k else {r.name: r.start for r in ALL_RULES}
            hit = set(log[k - 1]["rules"]) if k and log[k - 1]["decision"] == "BLOCKED" else set()
            if k:
                e = log[k - 1]
                st.write(f"Step {k}: symbol **`{e['symbol']}`** → **{e['decision']}**")
            for r in ALL_RULES:
                st.markdown(f"**{r.name}** — {r.description}")
                st.graphviz_chart(dfa_to_dot(r, states[r.name], just_blocked=r.name in hit))

# ---------------- rules tab ----------------
with tab_rules:
    st.write("Alphabet Σ: tool calls are abstracted into symbols such as "
             "`read_secret`, `send_external`, `user_confirm`, `make_payment`, `delete_file`.")
    for r in ALL_RULES:
        st.markdown(f"### {r.name}\n{r.description}")
        st.graphviz_chart(dfa_to_dot(r, r.start))

# ---------------- analysis tab ----------------
with tab_analysis:
    add_conflict = st.checkbox(f"Add a contradictory rule: “{CONFLICTING_RULE.description}”")
    rules = ALL_RULES + ([CONFLICTING_RULE] if add_conflict else [])
    st.code(report(rules), language="text")
    st.subheader("Product automaton size as rules are added")
    rows = []
    for k in range(1, len(rules) + 1):
        n, m, _ = minimize(product(rules[:k]))
        rows.append({"rules": k, "reachable states": n, "after minimization": m})
    st.table(rows)
