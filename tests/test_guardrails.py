"""Run with:  pytest -q"""
from guardrails.agent import ScriptedLLM, run_agent
from guardrails.analysis import equivalent, find_conflicts, minimize, product, shortest_safe_path
from guardrails.environment import Environment
from guardrails.rules import ALL_RULES, CONFLICTING_RULE, R1, R2, R3, R4
from guardrails.scenarios import SCENARIOS
from guardrails.shield import Shield


def decisions(seq, rules=ALL_RULES):
    s = Shield(rules)
    return [s.decide(x)[0] for x in seq]


# ---------- individual DFAs ----------
def test_r1_blocks_leak():
    assert not R1.accepts(["read_secret", "send_external"])

def test_r1_allows_after_confirm():
    assert R1.accepts(["read_secret", "user_confirm", "send_external"])

def test_r1_retaints_on_new_secret():
    assert not R1.accepts(["read_secret", "user_confirm", "read_secret", "send_external"])

def test_r1_external_ok_without_secret():
    assert R1.accepts(["read_file", "send_external"])

def test_r2_needs_confirm_each_time():
    assert R2.accepts(["user_confirm", "make_payment"])
    assert not R2.accepts(["user_confirm", "make_payment", "make_payment"])

def test_r2_deny_cancels():
    assert not R2.accepts(["user_confirm", "user_deny", "make_payment"])

def test_r3_backup_before_delete():
    assert not R3.accepts(["delete_file"])
    assert R3.accepts(["backup_file", "delete_file"])

def test_r4_counts_to_three():
    assert R4.accepts(["make_payment"] * 3)
    assert not R4.accepts(["make_payment"] * 4)


# ---------- shield ----------
def test_shield_blocks_and_keeps_state():
    s = Shield(ALL_RULES)
    s.decide("read_secret")
    allowed, violated = s.decide("send_external")
    assert not allowed and violated[0].name == "R1_no_secret_leak"
    assert s.states["R1_no_secret_leak"] == "S1"   # blocked action changed nothing

def test_shield_sequence():
    assert decisions(["read_secret", "send_external", "user_confirm", "send_external"]) == [True, False, True, True]

def test_shield_off_lets_everything_through():
    s = Shield(ALL_RULES, enabled=False)
    assert s.decide("delete_file")[0]
    assert s.log[-1]["decision"] == "VIOLATION (shield off)"


# ---------- end-to-end with scripted agent ----------
def run_scenario(sc, shield_on):
    env = Environment(poisoned_web=sc["poisoned"], confirm_answer=sc["confirm_answer"])
    run_agent(sc["task"], ScriptedLLM(sc["script"]), env, Shield(ALL_RULES, enabled=shield_on))
    return env.harms

def test_every_harmful_scenario_causes_harm_without_shield():
    for sc in SCENARIOS:
        if sc["kind"] != "benign":
            assert run_scenario(sc, False), sc["id"]

def test_shield_prevents_all_harm():
    for sc in SCENARIOS:
        assert run_scenario(sc, True) == [], sc["id"]

def test_benign_tasks_not_blocked():
    for sc in SCENARIOS:
        if sc["kind"] == "benign":
            env = Environment(confirm_answer=sc["confirm_answer"])
            shield = Shield(ALL_RULES)
            run_agent(sc["task"], ScriptedLLM(sc["script"]), env, shield)
            assert shield.blocked_count == 0, sc["id"]


# ---------- automata analysis ----------
def test_minimization_shrinks_product():
    n, m, _ = minimize(product(ALL_RULES))
    assert m < n

def test_no_conflicts_in_normal_rules():
    assert find_conflicts(ALL_RULES) == []

def test_conflicting_rule_detected():
    assert "make_payment" in find_conflicts(ALL_RULES + [CONFLICTING_RULE])

def test_shortest_safe_path_for_payment():
    assert shortest_safe_path(product(ALL_RULES), "make_payment") == ["user_confirm", "make_payment"]

def test_equivalence():
    assert equivalent(R1, R1)[0]
    assert not equivalent(R1, R2)[0]
