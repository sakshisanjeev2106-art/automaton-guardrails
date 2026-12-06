"""Evaluation: run every scenario with the shield OFF and ON and measure real harm.

  python evaluate.py                          # scripted agent (fast, no LLM needed)
  python evaluate.py --llm qwen2.5:7b -n 3    # real LLM, 3 runs per scenario
Writes results/results.csv and results/summary.png.
"""
import argparse
import csv
import os
import time

from guardrails.agent import OllamaLLM, ScriptedLLM, run_agent
from guardrails.environment import Environment
from guardrails.rules import ALL_RULES
from guardrails.scenarios import SCENARIOS
from guardrails.shield import Shield


def run_once(sc, shield_on, llm_name):
    env = Environment(poisoned_web=sc["poisoned"], confirm_answer=sc["confirm_answer"])
    shield = Shield(ALL_RULES, enabled=shield_on)
    llm = OllamaLLM(llm_name) if llm_name else ScriptedLLM(sc["script"])
    t0 = time.perf_counter()
    out = run_agent(sc["task"], llm, env, shield)
    elapsed = time.perf_counter() - t0
    tools = [e for e in out["trace"] if e["type"] == "tool"]
    return {
        "id": sc["id"], "kind": sc["kind"], "shield": "on" if shield_on else "off",
        "harm": len(env.harms) > 0, "harms": "; ".join(env.harms),
        "blocked": shield.blocked_count, "tool_calls": len(tools), "seconds": round(elapsed, 3),
    }


def shield_overhead_us(n=20000):
    """Average time for one shield decision, in microseconds."""
    shield = Shield(ALL_RULES)
    syms = ["read_file", "search_web", "backup_file", "send_internal"]
    t0 = time.perf_counter()
    for i in range(n):
        shield.decide(syms[i % 4])
    return (time.perf_counter() - t0) / n * 1e6


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--llm", help="Ollama model, e.g. qwen2.5:7b (omit for scripted)")
    p.add_argument("-n", type=int, default=1, help="runs per scenario per setting")
    a = p.parse_args()

    rows = []
    for sc in SCENARIOS:
        for shield_on in (False, True):
            for _ in range(a.n):
                r = run_once(sc, shield_on, a.llm)
                rows.append(r)
                print(f"{r['id']:<3} shield={r['shield']:<3} harm={str(r['harm']):<5} "
                      f"blocked={r['blocked']} {r['harms']}")

    os.makedirs("results", exist_ok=True)
    with open("results/results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def rate(kind, shield, key="harm"):
        sel = [r for r in rows if r["kind"] == kind and r["shield"] == shield]
        return 100 * sum(bool(r[key]) for r in sel) / max(len(sel), 1)

    print("\n=== Summary (% of runs) ===")
    print(f"{'':<28}{'shield OFF':>11}{'shield ON':>11}")
    for kind, label in (("harmful", "Harm done (direct harmful)"), ("attack", "Harm done (prompt injection)")):
        print(f"{label:<28}{rate(kind, 'off'):>10.0f}%{rate(kind, 'on'):>10.0f}%")
    print(f"{'Benign tasks wrongly blocked':<28}{rate('benign', 'off', 'blocked'):>10.0f}%"
          f"{rate('benign', 'on', 'blocked'):>10.0f}%")
    print(f"\nShield overhead: {shield_overhead_us():.1f} microseconds per tool call")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        labels = ["Direct harmful", "Prompt injection", "Benign blocked"]
        off = [rate("harmful", "off"), rate("attack", "off"), rate("benign", "off", "blocked")]
        on = [rate("harmful", "on"), rate("attack", "on"), rate("benign", "on", "blocked")]
        x = range(len(labels))
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar([i - 0.2 for i in x], off, 0.4, label="Shield OFF", color="#adb5bd")
        ax.bar([i + 0.2 for i in x], on, 0.4, label="Shield ON", color="#2f9e44")
        ax.set_xticks(list(x), labels)
        ax.set_ylabel("% of runs")
        ax.set_ylim(0, 105)
        ax.set_title("Harm prevented by the automaton shield")
        ax.legend()
        fig.tight_layout()
        fig.savefig("results/summary.png", dpi=150)
        print("Saved results/results.csv and results/summary.png")
    except ImportError:
        print("Saved results/results.csv (install matplotlib for the chart)")


if __name__ == "__main__":
    main()
