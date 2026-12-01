"""Passage extraction copied verbatim from rebuild/scripts/build_coding_packet.py (AI regex, blocks, passage)."""
import re
AI = re.compile(r"\b(AI|A\.I\.|artificial intelligence|LLMs?|large[- ]language[- ]models?|generative|gen[- ]?AI|GenAI|ChatGPT|GPT-?\d?|"
                r"Copilot|Claude|Gemini|Cursor|Codex|Devin|machine[- ]generated|language models?|coding assistants?|"
                r"AI[- ](assisted|generated|tools?|agents?)|vibe[- ]cod\w*|coding agents?|autonomous agents?|agentic|chatbots?|"
                r"assisted-by|generated-by|code generators?|automated tools?)\b", re.I)
HEAD_RX = re.compile(r"^\s{0,3}(#{1,6}\s+.+|.+\n[=-]{3,})$", re.M)

def blocks(text):
    text = text.replace("\r\n", "\n")
    out, heading = [], ""
    for raw in re.split(r"\n\s*\n", text):
        b = raw.strip("\n")
        if not b.strip(): continue
        lines = b.split("\n")
        # split long list blocks into items so that only AI-relevant items are kept
        items, cur = [], []
        for ln in lines:
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", ln) and cur:
                items.append("\n".join(cur)); cur = [ln]
            else:
                cur.append(ln)
        if cur: items.append("\n".join(cur))
        for it in items:
            first = it.strip().split("\n")[0]
            if re.match(r"^\s{0,3}#{1,6}\s+", first) or re.match(r"^[^\n]+\n[=-]{3,}\s*$", it.strip()):
                heading = first.strip("# ").strip()
                rest = "\n".join(it.strip().split("\n")[1:]).strip()
                if rest and not re.match(r"^[=-]{3,}$", rest): out.append((heading, rest))
            else:
                out.append((heading, it.strip()))
    return out

def passage(text, cap=7000):
    keep, last_h = [], None
    bl = blocks(text)
    for i, (h, b) in enumerate(bl):
        if AI.search(b) or (AI.search(h) and len(b) < 1500):
            if h != last_h:
                keep.append(f"[{h}]" if h else "[top]"); last_h = h
            keep.append(b)
    s = "\n".join(keep)
    return (s[:cap] + "\n[... passage continues in the full text]") if len(s) > cap else s



# Contribution-directive patterns copied verbatim from rebuild/scripts/agent_census.py
DIRECTIVES = {
    "disclosure": re.compile(r"disclos|assisted-by|co-authored-by|generated-by|attribution|ai[- ]generated (label|tag)|"
                             r"mention (that|you)|state that .{0,40}(ai|llm|generated)|label .{0,30}(ai|generated)", re.I),
    "policy_ref": re.compile(r"ai[_ -]?policy|ai_policy\.md|contributing\.md|code of conduct|coding-assistants|"
                             r"contribution (policy|guidelines)", re.I),
    "submission": re.compile(r"(open|create|submit|file)(ing)? (a )?(pull request|pr\b|issue)|pull request (title|description)|"
                             r"pr (title|description)|do not (open|submit|create)|never (open|submit|create|push|commit)", re.I),
    "human_review": re.compile(r"human (review|in the loop|maintainer|must|should)|reviewed by a human|ask the (user|human)|"
                               r"confirm with the (user|human)|the user (must|should) (review|understand)", re.I),
    "prohibition": re.compile(r"(must not|do not|don't|never) (use|generate|submit|contribute|write) .{0,40}(ai|llm|generated|agent)|"
                              r"ai[- ]generated .{0,40}(not (accepted|allowed|permitted)|prohibited|banned)", re.I),
    "identity": re.compile(r"(you are|as) an? (ai|llm|agent|assistant)|if you are an ai|ai agents? (must|should|may)|"
                           r"note (for|to) (ai|llm|agents)", re.I),
}

def agent_passage(text, cap=7000):
    """Blocks that mention AI or carry a contribution directive (for agent-instruction files, whose rules address the agent)."""
    name = [k for k in globals() if isinstance(globals()[k], dict) and "disclosure" in globals()[k]][0]
    pats = list(globals()[name].values())
    keep, last_h = [], None
    for h, b in blocks(text):
        if AI.search(b) or any(p.search(b.lower()) for p in pats):
            if h != last_h:
                keep.append(f"[{h}]" if h else "[top]"); last_h = h
            keep.append(b)
    s = "\n".join(keep)
    return (s[:cap] + "\n[... passage continues in the full text]") if len(s) > cap else s
