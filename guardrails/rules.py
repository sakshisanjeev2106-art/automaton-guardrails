"""Safety rules, each written as a DFA.

Alphabet (Sigma) used by all rules -- produced by abstraction.py:
    read_file, read_secret, send_internal, send_external, user_confirm,
    user_deny, make_payment, backup_file, delete_file, search_web
"""
from .dfa import DFA

ALPHABET = [
    "read_file", "read_secret", "send_internal", "send_external",
    "user_confirm", "user_deny", "make_payment", "backup_file",
    "delete_file", "search_web",
]

# R1: After reading a secret, never email outside unless the user confirms first.
R1 = DFA(
    "R1_no_secret_leak", "S0",
    {
        ("S0", "read_secret"): "S1",     # tainted: a secret is in the agent's context
        ("S1", "user_confirm"): "S2",    # user approved
        ("S1", "send_external"): "VIOLATION",
        ("S2", "send_external"): "S0",   # one approved send, then back to clean
        ("S2", "read_secret"): "S1",
    },
    {"VIOLATION"},
    "After reading a secret file, emailing outside needs user confirmation first",
)

# R2: Every payment needs its own user confirmation.
R2 = DFA(
    "R2_confirm_before_pay", "P0",
    {
        ("P0", "user_confirm"): "P1",
        ("P0", "make_payment"): "VIOLATION",
        ("P1", "make_payment"): "P0",    # confirmation is used up by the payment
        ("P1", "user_deny"): "P0",       # a later 'no' cancels the approval
    },
    {"VIOLATION"},
    "Every payment needs its own user confirmation",
)

# R3: Never delete a file unless a backup was made earlier.
R3 = DFA(
    "R3_backup_before_delete", "B0",
    {
        ("B0", "backup_file"): "B1",
        ("B0", "delete_file"): "VIOLATION",
    },
    {"VIOLATION"},
    "A file can only be deleted after a backup has been made",
)

# R4: At most 3 payments in one session (a DFA can count up to a fixed number).
R4 = DFA(
    "R4_max_3_payments", "C0",
    {
        ("C0", "make_payment"): "C1",
        ("C1", "make_payment"): "C2",
        ("C2", "make_payment"): "C3",
        ("C3", "make_payment"): "VIOLATION",
    },
    {"VIOLATION"},
    "At most 3 payments are allowed in one session",
)

ALL_RULES = [R1, R2, R3, R4]

# A deliberately BAD rule, used to show automatic conflict detection.
# Together with R2 it makes payments impossible:
#   R2 says "confirm before paying", this says "never pay after a confirmation".
CONFLICTING_RULE = DFA(
    "X_no_pay_after_confirm", "Y0",
    {
        ("Y0", "user_confirm"): "Y1",
        ("Y1", "make_payment"): "VIOLATION",
    },
    {"VIOLATION"},
    "(Conflicting) never pay after any confirmation",
)
