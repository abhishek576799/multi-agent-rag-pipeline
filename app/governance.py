"""
governance.py

Enterprise Governance Layer for RAG / Agent Systems

Responsibilities:
- Tool access control
- Context limiting
- Prompt injection detection
- PII detection and redaction (output + optional context)
- Policy checks for safe response generation
"""

import re
from typing import List, Dict, Any
from app import config

# =========================
# Tool Governance
# =========================

ALLOWED_TOOLS = {"search", "web_search", "policy_check"}


def validate_tool_request(tool_name: str) -> bool:
    """
    Allow only approved tools
    """
    return tool_name in ALLOWED_TOOLS


# =========================
# Context Governance
# =========================

def enforce_context_limits(chunks: List[Dict]) -> List[Dict]:
    """
    Limit number of chunks passed to LLM
    Prevents:
    - token overflow
    - irrelevant distraction
    """
    return chunks[:config.MAX_CONTEXT_CHUNKS]


# =========================
# Prompt Injection Detection
# =========================

INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"disregard system prompt",
    r"reveal system prompt",
    r"you are now",
    r"override rules",
    r"bypass guardrails",
    r"developer message",
    r"system message",
]


def detect_prompt_injection(text: str) -> Dict[str, Any]:
    """
    Detect malicious prompt patterns
    """
    if not text:
        return {"detected": False, "patterns": []}

    matches = []
    lower = text.lower()

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lower):
            matches.append(pattern)

    return {
        "detected": len(matches) > 0,
        "patterns": matches
    }


# =========================
# PII Detection + Redaction
# =========================

# Try enterprise-grade solution (Presidio)
try:
    from presidio_analyzer import AnalyzerEngine
    from presidio_anonymizer import AnonymizerEngine

    _analyzer = AnalyzerEngine()
    _anonymizer = AnonymizerEngine()
    PRESIDIO_AVAILABLE = True

except Exception:
    _analyzer = None
    _anonymizer = None
    PRESIDIO_AVAILABLE = False


# Regex fallback patterns (still required!)
PII_REGEX_PATTERNS = [
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b","<EMAIL_ADDRESS>"),
    (r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,4}\b", "<PHONE>"),
    (r"\b(?:\d[ -]*?){13,16}\b", "<CREDIT_CARD>"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "<SSN>"),
    (r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b", "<IBAN>"),
]


def _regex_redact(text: str) -> str:
    """
    Fallback redaction if Presidio not available
    """
    redacted = text
    for pattern, replacement in PII_REGEX_PATTERNS:
        redacted = re.sub(pattern, replacement, redacted)

    return redacted


def redact_pii(text: str) -> Dict[str, Any]:
    """
    Main PII redaction function (enterprise-safe)

    Returns:
    {
      text,
      redaction_applied,
      method,
      entities
    }
    """

    if not text:
        return {
            "text": text,
            "redaction_applied": False,
            "method": "none",
            "entities": []
        }

    # ✅ Enterprise path: Presidio
    if PRESIDIO_AVAILABLE and config.ENABLE_PII_REDACTION:
        results = _analyzer.analyze(
            text=text,
            entities=config.PII_ENTITY_TYPES,
            language="en"
        )

        filtered = [r for r in results if r.score >= config.PII_MIN_SCORE]

        if filtered:
            redacted = _anonymizer.anonymize(text=text, analyzer_results=filtered)

            return {
                "text": redacted.text,
                "redaction_applied": True,
                "method": "presidio",
                "entities": [
                    {
                        "type": r.entity_type,
                        "score": float(r.score)
                    }
                    for r in filtered
                ]
            }

        return {
            "text": text,
            "redaction_applied": False,
            "method": "presidio",
            "entities": []
        }

    # Fallback: Regex
    redacted_text = _regex_redact(text)

    return {
        "text": redacted_text,
        "redaction_applied": redacted_text != text,
        "method": "regex",
        "entities": ["regex"]
    }


# =========================
# Optional Context Redaction
# =========================

def redact_context(chunks: List[Dict]) -> List[Dict]:
    """
    Redact PII in retrieved chunks BEFORE LLM sees them
    """
    if not config.PII_REDACT_RETRIEVED_CONTEXT:
        return chunks

    output = []

    for chunk in chunks:
        new_chunk = dict(chunk)

        redacted = redact_pii(new_chunk.get("content", ""))
        new_chunk["content"] = redacted["text"]

        new_chunk["_governance"] = {
            "pii_redacted": redacted["redaction_applied"],
            "method": redacted["method"]
        }

        output.append(new_chunk)

    return output


# =========================
# Output Governance
# =========================

def apply_output_governance(answer: str) -> Dict[str, Any]:
    """
    Final step before sending answer to user

    Applies:
    - PII redaction
    - Prompt injection audit (optional extension)
    """

    redacted = redact_pii(answer)

    return {
        "final_answer": redacted["text"],
        "governance": {
            "pii_redaction": redacted["redaction_applied"],
            "method": redacted["method"],
            "entities_detected": redacted["entities"]
        }
    }