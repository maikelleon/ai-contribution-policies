# Search terms

File names scanned along the full history of every candidate repository (regular expressions, case-insensitive):

```
AGENT_RE = re.compile(r"(^|/)(agents?\.md|claude\.md|gemini\.md)$|^\.github/copilot-instructions\.md$|^\.cursorrules$"
                      r"|^\.cursor/rules/|^\.windsurfrules$|^\.clinerules$|^\.github/(instructions|agents)/", re.I)
POLICY_RE = re.compile(r"(^|/)contributing[^/]*$|pull_request_template|^\.github/pull_request_template/|ai[_-]?policy|"
                       r"aitoolpolicy|genai|coding-assistants|code-provenance", re.I)
```

Passages kept for coding: every block that mentions generative AI, by this expression (agent-instruction files also keep blocks with contribution directives):

```
AI = re.compile(r"\b(AI|A\.I\.|artificial intelligence|LLMs?|large[- ]language[- ]models?|generative|gen[- ]?AI|GenAI|ChatGPT|GPT-?\d?|"
                r"Copilot|Claude|Gemini|Cursor|Codex|Devin|machine[- ]generated|language models?|coding assistants?|"
                r"AI[- ](assisted|generated|tools?|agents?)|vibe[- ]cod\w*|coding agents?|autonomous agents?|agentic|chatbots?|"
                r"assisted-by|generated-by|code generators?|automated tools?)\b", re.I)
```

Onset search (issues and pull requests of each adopter and its governance repository, earliest first):

```
TERMS = {"A": '("AI policy" OR "LLM policy" OR "AI-generated" OR "LLM-generated" OR "generative AI" OR "AI-assisted")',
         "B": '("AI contributions" OR "AI tools" OR "AI usage" OR "use of AI" OR "Assisted-by" OR "AGENTS.md")'}
```
