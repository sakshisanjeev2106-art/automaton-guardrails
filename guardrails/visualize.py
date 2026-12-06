"""Draw rule DFAs with Graphviz, highlighting the current state."""
from collections import defaultdict


def dfa_to_dot(dfa, current=None, just_blocked=False):
    lines = [
        "digraph {",
        "  rankdir=LR; bgcolor=transparent;",
        '  node [shape=circle, style=filled, fontname="Helvetica", fontsize=11];',
        '  edge [fontname="Helvetica", fontsize=9];',
        '  __start [shape=point, width=0.1];',
        f'  __start -> "{dfa.start}";',
    ]
    for s in sorted(dfa.states):
        if s in dfa.violation:
            fill = "#ff6b6b" if just_blocked else "#ffd6d6"
            shape = "doubleoctagon"
        elif s == current:
            fill, shape = "#ffd43b", "doublecircle"
        else:
            fill, shape = "#ffffff", "circle"
        pen = ', penwidth=3' if s == current else ""
        lines.append(f'  "{s}" [fillcolor="{fill}", shape={shape}{pen}];')
    # merge parallel edges into one label
    edges = defaultdict(list)
    for (q, a), t in dfa.transitions.items():
        edges[(q, t)].append(a)
    for (q, t), labels in edges.items():
        color = "#c92a2a" if t in dfa.violation else "#495057"
        lines.append(f'  "{q}" -> "{t}" [label="{", ".join(labels)}", color="{color}", fontcolor="{color}"];')
    lines.append('  label="other symbols: stay in the same state"; fontsize=9; fontcolor="#868e96";')
    lines.append("}")
    return "\n".join(lines)


def render_png(dfa, path, current=None):
    """Save a PNG (needs the Graphviz program installed)."""
    import graphviz
    g = graphviz.Source(dfa_to_dot(dfa, current))
    return g.render(path, format="png", cleanup=True)
