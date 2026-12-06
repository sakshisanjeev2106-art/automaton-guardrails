"""A minimal Deterministic Finite Automaton (DFA) used as a safety rule.

Formal view (as in the Theory of Automata course):
    M = (Q, Sigma, delta, q0, F)
    Q      -> states            (collected from the transition table)
    Sigma  -> alphabet          (abstract tool-call symbols, see abstraction.py)
    delta  -> transitions       {(state, symbol): next_state}
    q0     -> start             the initial state
    F      -> safe states       every state that is NOT a violation (trap) state

Any (state, symbol) pair missing from the table is a self-loop: the symbol is
irrelevant to this rule, so the DFA stays where it is. This keeps every rule
small while still making delta a *total* function over Sigma.
"""


class DFA:
    def __init__(self, name, start, transitions, violation, description=""):
        self.name = name
        self.start = start
        self.transitions = dict(transitions)
        self.violation = set(violation)
        self.description = description

    # --- core behaviour -------------------------------------------------
    def step(self, state, symbol):
        """delta(state, symbol). Missing entries are self-loops."""
        return self.transitions.get((state, symbol), state)

    def run(self, symbols):
        """Run a whole string of symbols. Returns the list of visited states."""
        state, path = self.start, [self.start]
        for s in symbols:
            state = self.step(state, s)
            path.append(state)
        return path

    def accepts(self, symbols):
        """True if the string never enters a violation state (a 'safe' string)."""
        return not any(q in self.violation for q in self.run(symbols))

    # --- helpers --------------------------------------------------------
    @property
    def states(self):
        qs = {self.start} | set(self.violation)
        for (q, _), t in self.transitions.items():
            qs.add(q)
            qs.add(t)
        return qs

    @property
    def symbols(self):
        return {a for (_, a) in self.transitions}

    def __repr__(self):
        return f"DFA({self.name}, states={sorted(self.states)})"
