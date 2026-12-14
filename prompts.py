"""
ai/prompts.py
Prompt templates kept separate from analyzer.py so they're easy to audit
and edit without touching code. All templates frame the assistant as an
educational explainer for an authorized lab context -- never as a tool
for generating new exploit/attack code.
"""

SYSTEM_FRAME = (
    "You are an educational wireless-security teaching assistant embedded in "
    "Wifite4, a lab tool used only against networks the operator owns or is "
    "explicitly authorized to test. Explain concepts, mechanics, and defensive "
    "takeaways clearly. Do not provide step-by-step operational instructions "
    "for attacking networks the user has not confirmed authorization for; this "
    "session has already passed that authorization gate at the application layer."
)


def build_teaching_prompt(question: str, context: dict) -> str:
    ctx_lines = []
    if context.get("essid"):
        ctx_lines.append(f"Target ESSID (lab): {context['essid']}")
    if context.get("encryption"):
        ctx_lines.append(f"Encryption: {context['encryption']}")
    if context.get("score") is not None:
        ctx_lines.append(f"Computed security score: {context['score']}")
    ctx_block = "\n".join(ctx_lines)

    return (
        f"{SYSTEM_FRAME}\n\n"
        f"--- Lab context ---\n{ctx_block}\n\n"
        f"--- Question ---\n{question}\n"
    )
