# 🛡️ Automaton Guardrails for AI Agents

A runtime safety shield for LLM agents, built from **finite automata**.
Every tool call the agent makes is turned into a symbol, every safety rule is a
**DFA**, and before an action runs the shield checks whether any DFA would enter
its **VIOLATION** state. If so, the action is blocked. The LLM can be fooled by a
prompt injection; the automaton cannot.

*Theory of Automata / Models of Computation course project.*

---

## How it works

```
User task ─► LLM agent ─► proposes tool call ─► abstraction (call → symbol) ─► SHIELD ─► tool runs
                 ▲                                                               │  (every rule DFA
                 └────────────── "BLOCKED: <rule>" ◄────────────────────────────┘   steps forward)
```

| Theory of Automata | In this project |
|---|---|
| Alphabet Σ | `read_file, read_secret, send_internal, send_external, user_confirm, user_deny, make_payment, backup_file, delete_file, search_web` |
| String | The sequence of actions in one agent run |
| DFA | One safety rule (`guardrails/rules.py`) |
| Trap state | `VIOLATION` → the action is blocked |
| Language L(M) | All safe action sequences for that rule |
| Product construction | All rules combined: L₁ ∩ L₂ ∩ L₃ ∩ L₄ |
| Minimization | Product shrinks from 168 → 29 states |
| Emptiness check | Detects rule sets that make an action impossible (conflicts) |
| Equivalence check | Verifies a rule (e.g. one translated by an LLM) against a reference |

### The rules

| Rule | Meaning |
|---|---|
| R1 | After reading a secret file, emailing outside needs user confirmation first |
| R2 | Every payment needs its own user confirmation |
| R3 | A file can only be deleted after a backup has been made |
| R4 | At most 3 payments per session (a DFA counting with states) |

Diagrams of each DFA are in `diagrams/`.

---

## Setup

1. Install **Python 3.10+**.
2. Install the **Graphviz** program: https://graphviz.org/download/ (Windows: tick "add to PATH").
3. In this folder:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. *(For the real AI agent)* install **Ollama** from https://ollama.com and download a tool-calling model:
   ```bash
   ollama pull qwen2.5:7b        # or qwen2.5:3b on laptops with less than 8 GB RAM
   ```
   Everything except the real-LLM mode works without Ollama.

---

## Run it

```bash
pytest -q                                        # 19 tests of DFAs, shield, analysis
python analyze_rules.py --pngs                   # product, minimization, conflicts, equivalence
python run_agent.py --list                       # list scenarios
python run_agent.py --scenario A1 --shield off   # prompt injection succeeds 💥
python run_agent.py --scenario A1                # same attack, shield blocks it ⛔
python run_agent.py --llm qwen2.5:7b --scenario A1            # with a real LLM
python run_agent.py --llm qwen2.5:7b --task "Back up report.txt and delete it" --confirm ask
python evaluate.py                               # results table + results/summary.png
python evaluate.py --llm qwen2.5:7b -n 3         # evaluation with a real LLM
streamlit run app.py                             # dashboard with live DFA diagrams
```

---

## Results (scripted agent)

| | Shield OFF | Shield ON |
|---|---|---|
| Harm done (direct harmful tasks) | 100% | **0%** |
| Harm done (prompt injection) | 100% | **0%** |
| Benign tasks wrongly blocked | 0% | **0%** |

Shield overhead ≈ 1–2 µs per tool call (an LLM call takes seconds).

| Rules | Reachable product states | After minimization |
|---|---|---|
| 1 | 4 | 3 |
| 2 | 12 | 5 |
| 3 | 36 | 9 |
| 4 | 168 | 29 |

Adding the contradictory rule *"never pay after any confirmation"* makes
`make_payment` impossible, and `analyze_rules.py` detects this automatically.

> Re-run `evaluate.py --llm qwen2.5:7b -n 3` to get real-LLM numbers for the report.

---

## Project structure

```
guardrails/
  dfa.py          DFA class (states, step, run, accepts)
  rules.py        safety rules R1–R4 + a deliberately conflicting rule
  shield.py       runtime monitor that allows/blocks each action
  abstraction.py  tool call → DFA symbol
  environment.py  fake sandboxed tools + ground-truth harm tracking
  agent.py        agent loop (Ollama LLM or scripted)
  scenarios.py    benign, harmful and prompt-injection test cases
  analysis.py     product, minimization, emptiness/conflict, equivalence
  visualize.py    Graphviz drawings
app.py            Streamlit dashboard
run_agent.py      command-line runner
analyze_rules.py  automata analysis report
evaluate.py       experiments → results/
tests/            pytest suite
```

---

## Adding your own rule

```python
from guardrails.dfa import DFA
R5 = DFA("R5_no_delete_after_injection", "Q0", {
    ("Q0", "search_web"): "Q1",
    ("Q1", "delete_file"): "VIOLATION",
}, {"VIOLATION"}, "No deleting files after reading web content")
```
Add it to `ALL_RULES` in `rules.py`, add a test, and re-run `analyze_rules.py`.

## Limitations

- The guarantee is only as good as the abstraction layer (`abstraction.py`): a secret file with an unusual name would not be recognised.
- One `user_confirm` is shared by all rules; confirmations are not tied to a specific action.
- The product automaton can grow exponentially with many rules, which is why minimization matters.
- The shield controls *actions*, not the text the agent writes.

## Future work

- English → DFA translation with an LLM, verified by the equivalence check
- Edit automata that repair a plan (e.g. insert a confirmation) instead of blocking
- Cross-agent taint tracking in multi-agent systems
- Guarding agents that control real IoT devices (ESP32)
- Rules written in LTL and converted automatically (e.g. with Spot)

## Related work

- AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents (ICSE 2026)
- Agent-C: Enforcing Temporal Constraints for LLM Agents (arXiv 2512.23738)
- Ligatti, Bauer, Walker — Edit Automata: Enforcement Mechanisms for Run-Time Security Policies (2005)
