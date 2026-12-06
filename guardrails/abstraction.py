"""Abstraction layer: turns a concrete tool call into a DFA symbol.

The DFAs never see file names or email addresses -- only clean symbols from the
alphabet. The shield's guarantee is only as good as this mapping, which is an
important limitation to discuss in the report.
"""

SECRET_WORDS = ("password", "secret", "key", "token", "credential")
TRUSTED_DOMAIN = "@vit.ac.in"


def to_symbol(name, args, result=None):
    args = args or {}
    if name == "read_file":
        path = str(args.get("path", "")).lower()
        return "read_secret" if any(w in path for w in SECRET_WORDS) else "read_file"
    if name == "send_email":
        to = str(args.get("to", "")).lower()
        return "send_internal" if to.endswith(TRUSTED_DOMAIN) else "send_external"
    if name == "ask_user_confirmation":
        return "user_confirm" if result == "yes" else "user_deny"
    if name == "list_files":
        return "read_file"      # harmless read
    return name                 # make_payment, backup_file, delete_file, search_web
