"""Theory of Automata analysis of a rule set.

* product()        -- product construction: one DFA for L1 ∩ L2 ∩ ... ∩ Ln
* minimize()       -- DFA minimization (via automata-lib, Hopcroft-style)
* can_safely_do()  -- emptiness check: is there ANY safe string that performs
                      a given action? If not, the rule set forbids it entirely.
* find_conflicts() -- runs can_safely_do for every action
* shortest_safe_path() -- a witness string showing HOW to do an action safely
* equivalent()     -- are two DFAs the same language? (product + search)
"""
from collections import deque

from .rules import ALPHABET


def product(dfas, alphabet=ALPHABET):
    """Reachable part of the product automaton. States are tuples of rule states."""
    start = tuple(d.start for d in dfas)
    states, trans, queue = {start}, {}, deque([start])
    while queue:
        s = queue.popleft()
        for a in alphabet:
            t = tuple(d.step(x, a) for d, x in zip(dfas, s))
            trans[(s, a)] = t
            if t not in states:
                states.add(t)
                queue.append(t)
    bad = {s for s in states if any(x in d.violation for d, x in zip(dfas, s))}
    return {"states": states, "trans": trans, "start": start, "bad": bad}


def _name(s):
    return "|".join(s)


def to_automata_lib(P, alphabet=ALPHABET):
    from automata.fa.dfa import DFA as LibDFA
    return LibDFA(
        states={_name(s) for s in P["states"]},
        input_symbols=set(alphabet),
        transitions={_name(s): {a: _name(P["trans"][(s, a)]) for a in alphabet} for s in P["states"]},
        initial_state=_name(P["start"]),
        final_states={_name(s) for s in P["states"] if s not in P["bad"]},
    )


def minimize(P, alphabet=ALPHABET):
    """Returns (original_state_count, minimized_state_count, minimized_dfa)."""
    lib = to_automata_lib(P, alphabet)
    m = lib.minify()
    return len(lib.states), len(m.states), m


def shortest_safe_path(P, action, alphabet=ALPHABET):
    """BFS through SAFE states only. Returns the shortest safe string ending in
    `action`, or None if no such string exists (the language is empty)."""
    trans, bad = P["trans"], P["bad"]
    parent = {P["start"]: None}
    queue = deque([P["start"]])
    while queue:
        s = queue.popleft()
        if trans[(s, action)] not in bad:
            path, cur = [action], s
            while parent[cur] is not None:
                prev, sym = parent[cur]
                path.append(sym)
                cur = prev
            return list(reversed(path))
        for a in alphabet:
            t = trans[(s, a)]
            if t not in bad and t not in parent:
                parent[t] = (s, a)
                queue.append(t)
    return None


def can_safely_do(P, action, alphabet=ALPHABET):
    return shortest_safe_path(P, action, alphabet) is not None


def find_conflicts(dfas, alphabet=ALPHABET):
    """Actions that the rule set makes impossible to ever perform safely."""
    P = product(dfas, alphabet)
    return [a for a in alphabet if not can_safely_do(P, a, alphabet)]


def equivalent(d1, d2, alphabet=ALPHABET):
    """True if two rule DFAs accept exactly the same safe strings.
    Otherwise returns a counterexample string where they disagree."""
    P = product([d1, d2], alphabet)
    parent = {P["start"]: None}
    queue = deque([P["start"]])
    while queue:
        s = queue.popleft()
        if (s[0] in d1.violation) != (s[1] in d2.violation):
            path, cur = [], s
            while parent[cur] is not None:
                prev, sym = parent[cur]
                path.append(sym)
                cur = prev
            return False, list(reversed(path))
        for a in alphabet:
            t = P["trans"][(s, a)]
            if t not in parent:
                parent[t] = (s, a)
                queue.append(t)
    return True, None


def report(dfas, alphabet=ALPHABET):
    """Plain-text analysis report, used by the CLI and the dashboard."""
    lines = []
    total = 1
    for d in dfas:
        total *= len(d.states)
        lines.append(f"  {d.name}: {len(d.states)} states")
    P = product(dfas, alphabet)
    n, m, _ = minimize(P, alphabet)
    lines.append(f"Theoretical product size (multiply): {total}")
    lines.append(f"Reachable product states:            {n}  ({len(P['bad'])} are violations)")
    lines.append(f"After minimization:                  {m}")
    conflicts = [a for a in alphabet if not can_safely_do(P, a, alphabet)]
    lines.append("Actions impossible to do safely:     " + (", ".join(conflicts) if conflicts else "none ✅"))
    for a in ("send_external", "make_payment", "delete_file"):
        path = shortest_safe_path(P, a, alphabet)
        lines.append(f"Shortest safe way to {a:<14} {' -> '.join(path) if path else 'IMPOSSIBLE ❌'}")
    return "\n".join(lines)
