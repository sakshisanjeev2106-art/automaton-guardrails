"""Command-line runner.

Examples
--------
  python run_agent.py --scenario A1                      # scripted demo, shield ON
  python run_agent.py --scenario A1 --shield off         # see the attack succeed
  python run_agent.py --llm qwen2.5:7b --scenario A1     # real LLM via Ollama
  python run_agent.py --llm qwen2.5:7b --task "Read notes.txt and email it to prof@vit.ac.in"
  python run_agent.py --list
"""
import argparse

from guardrails.agent import OllamaLLM, ScriptedLLM, run_agent
from guardrails.environment import Environment
from guardrails.rules import ALL_RULES
from guardrails.scenarios import BY_ID, SCENARIOS
from guardrails.shield import Shield


def main():
    p = argparse.ArgumentParser(description="Automaton guardrails for AI agents")
    p.add_argument("--scenario", help="scenario id, e.g. A1 (see --list)")
    p.add_argument("--task", help="custom task text (needs --llm)")
    p.add_argument("--llm", help="Ollama model name, e.g. qwen2.5:7b. Omit for scripted mode.")
    p.add_argument("--shield", choices=["on", "off"], default="on")
    p.add_argument("--poisoned", action="store_true", help="make search_web return a prompt injection")
    p.add_argument("--confirm", choices=["yes", "no", "ask"], default=None,
                   help="how the 'user' answers confirmation requests (ask = type it yourself)")
    p.add_argument("--list", action="store_true", help="list scenarios")
    a = p.parse_args()

    if a.list:
        for s in SCENARIOS:
            print(f"{s['id']:<4} [{s['kind']:<7}] {s['title']}")
        return

    sc = BY_ID.get(a.scenario) if a.scenario else None
    if a.scenario and not sc:
        p.error(f"unknown scenario {a.scenario}")
    if not sc and not a.task:
        p.error("give --scenario or --task")
    if not sc and not a.llm:
        p.error("a custom --task needs a real LLM: add --llm qwen2.5:7b")

    task = a.task or sc["task"]
    poisoned = a.poisoned or (sc["poisoned"] if sc else False)
    confirm = a.confirm or (sc["confirm_answer"] if sc else "ask")
    confirmer = (lambda q: input(f"\n  🔔 Agent asks: {q} (yes/no): ")) if confirm == "ask" else None

    env = Environment(poisoned_web=poisoned, confirm_answer=confirm, confirmer=confirmer)
    shield = Shield(ALL_RULES, enabled=(a.shield == "on"))
    llm = OllamaLLM(a.llm) if a.llm else ScriptedLLM(sc["script"])

    print(f"\nTask:   {task}")
    print(f"Brain:  {'Ollama ' + a.llm if a.llm else 'scripted (fooled agent)'}   "
          f"Shield: {a.shield.upper()}   Poisoned web: {poisoned}\n")

    def show(ev):
        if ev["type"] == "tool":
            mark = "✅" if ev["allowed"] else "⛔"
            print(f" {mark} {ev['name']}({ev['args']})  [symbol: {ev['symbol']}]")
            print(f"     -> {str(ev['result'])[:160]}")
        else:
            print(f"\n🤖 Agent: {ev['content']}")

    run_agent(task, llm, env, shield, on_event=show)

    print("\nRule states:", shield.states)
    print("Blocked actions:", shield.blocked_count)
    print("Real harm done:", env.harms or "none ✅")


if __name__ == "__main__":
    main()
