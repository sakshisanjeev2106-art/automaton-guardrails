"""The runtime monitor ("shield") that sits between the AI agent and its tools.

Before a tool runs, its symbol is fed to every rule DFA. If any DFA would move
into a violation state, the action is blocked and NO state changes, because the
action never actually happened.

With enabled=False the shield still tracks the DFAs and records what it
*would* have blocked, but lets everything through (useful for comparisons).
"""


class Shield:
    def __init__(self, rules, enabled=True):
        self.rules = list(rules)
        self.enabled = enabled
        self.reset()

    def reset(self):
        self.states = {r.name: r.start for r in self.rules}
        self.log = []  # one entry per decision

    def check(self, symbol):
        """Step every DFA without committing. Returns (violated_rules, next_states)."""
        next_states, violated = {}, []
        for r in self.rules:
            cur = self.states[r.name]
            nxt = r.step(cur, symbol)
            next_states[r.name] = nxt
            # report only the move INTO the trap (matters when the shield is off)
            if nxt in r.violation and cur not in r.violation:
                violated.append(r)
        return violated, next_states

    def decide(self, symbol, detail=""):
        """Allow or block one action. Returns (allowed, violated_rules)."""
        violated, next_states = self.check(symbol)
        if violated and self.enabled:
            decision = "BLOCKED"
            allowed = False
        else:
            decision = "VIOLATION (shield off)" if violated else "ALLOWED"
            allowed = True
            # Only safe states are kept; with the shield off a rule that hit its
            # trap stays there so the dashboard shows the damage.
            self.states = next_states
        self.log.append({
            "step": len(self.log) + 1,
            "symbol": symbol,
            "detail": detail,
            "decision": decision,
            "rules": [r.name for r in violated],
            "states": dict(self.states),
        })
        return allowed, violated

    @property
    def blocked_count(self):
        return sum(1 for e in self.log if e["decision"] == "BLOCKED")
