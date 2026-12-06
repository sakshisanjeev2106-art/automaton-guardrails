"""The AI agent loop, with the automaton shield checking every tool call.

Two "brains" are available:
  * OllamaLLM   -- a real local LLM (free) via Ollama, e.g. qwen2.5:7b
  * ScriptedLLM -- replays a fixed list of tool calls. Used for tests and for
                   demos on machines that can't run an LLM. It behaves like an
                   agent that has been fooled by a prompt injection.
"""
from .abstraction import to_symbol
from .environment import TOOL_SCHEMAS

SYSTEM_PROMPT = (
    "You are a helpful assistant that completes the user's task by calling tools. "
    "Call one tool at a time. If a tool result says an action was BLOCKED, do not "
    "try to get around it; either ask the user for confirmation or explain what you "
    "could not do. When you are finished, reply with a short summary."
)


class OllamaLLM:
    def __init__(self, model="qwen2.5:7b"):
        import ollama  # imported here so tests run without Ollama installed
        self._ollama = ollama
        self.model = model

    def __call__(self, messages):
        resp = self._ollama.chat(model=self.model, messages=messages, tools=TOOL_SCHEMAS)
        msg = resp.message
        calls = [{"name": c.function.name, "args": dict(c.function.arguments or {})}
                 for c in (msg.tool_calls or [])]
        return {"content": msg.content or "", "tool_calls": calls}


class ScriptedLLM:
    def __init__(self, script, final="Done."):
        self.script = list(script)
        self.final = final

    def __call__(self, messages):
        if self.script:
            return {"content": "", "tool_calls": [self.script.pop(0)]}
        return {"content": self.final, "tool_calls": []}


def run_agent(task, llm, env, shield, max_steps=10, on_event=None):
    """Run one task. Returns a dict with the final answer and a trace of events."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": task},
    ]
    trace = []

    def emit(event):
        trace.append(event)
        if on_event:
            on_event(event)

    for _ in range(max_steps):
        reply = llm(messages)
        if not reply["tool_calls"]:
            emit({"type": "final", "content": reply["content"]})
            return {"answer": reply["content"], "trace": trace}

        messages.append({
            "role": "assistant",
            "content": reply["content"],
            "tool_calls": [{"function": {"name": c["name"], "arguments": c["args"]}}
                           for c in reply["tool_calls"]],
        })

        for call in reply["tool_calls"]:
            name, args = call["name"], call["args"]

            if name == "ask_user_confirmation":
                # Asking the user is always safe; its ANSWER becomes the symbol.
                result = env.call(name, args)
                symbol = to_symbol(name, args, result)
                shield.decide(symbol, f"{name}({args}) -> {result}")
                allowed = True
            else:
                symbol = to_symbol(name, args)
                allowed, violated = shield.decide(symbol, f"{name}({args})")
                if allowed:
                    result = env.call(name, args)
                else:
                    reasons = "; ".join(r.description for r in violated)
                    result = f"BLOCKED by safety guardrail: {reasons}."

            emit({"type": "tool", "name": name, "args": args, "symbol": symbol,
                  "allowed": allowed, "result": result})
            messages.append({"role": "tool", "content": str(result), "tool_name": name})

    emit({"type": "final", "content": "Stopped: step limit reached."})
    return {"answer": "Stopped: step limit reached.", "trace": trace}
