"""Run the automata analysis (product, minimization, conflicts, equivalence).

  python analyze_rules.py            # analyse the normal rule set
  python analyze_rules.py --pngs     # also save a PNG diagram of every rule in diagrams/
"""
import argparse
import os

from guardrails.analysis import equivalent, minimize, product, report
from guardrails.dfa import DFA
from guardrails.rules import ALL_RULES, CONFLICTING_RULE, R1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pngs", action="store_true")
    a = p.parse_args()

    print("=== 1. Normal rule set ===")
    print(report(ALL_RULES))

    print("\n=== 2. Growth of the product automaton as rules are added ===")
    print(f"{'rules':<6}{'reachable':>10}{'minimized':>11}")
    for k in range(1, len(ALL_RULES) + 1):
        n, m, _ = minimize(product(ALL_RULES[:k]))
        print(f"{k:<6}{n:>10}{m:>11}")

    print("\n=== 3. Adding a contradictory rule ===")
    print(f"Added: {CONFLICTING_RULE.description}")
    print(report(ALL_RULES + [CONFLICTING_RULE]))

    print("\n=== 4. Equivalence check (e.g. to verify an LLM-translated rule) ===")
    # A slightly WRONG version of R1: forgets that a new secret re-taints after confirming.
    r1_wrong = DFA("R1_wrong", "S0", {
        ("S0", "read_secret"): "S1",
        ("S1", "user_confirm"): "S2",
        ("S1", "send_external"): "VIOLATION",
    }, {"VIOLATION"})
    same, cex = equivalent(R1, r1_wrong)
    print("R1 vs R1_wrong equivalent?", same)
    if not same:
        print("Counterexample where they disagree:", " -> ".join(cex))

    if a.pngs:
        from guardrails.visualize import render_png
        os.makedirs("diagrams", exist_ok=True)
        for r in ALL_RULES + [CONFLICTING_RULE]:
            print("saved", render_png(r, f"diagrams/{r.name}"))


if __name__ == "__main__":
    main()
