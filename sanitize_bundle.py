
import re
from pathlib import Path

source = Path("test_review_bundle.txt")
destination = Path("test_review_bundle_sanitized.txt")

text = source.read_text(encoding="utf-8")

# Redact common key-value secrets.
patterns = [
    # password=..., api_key: ..., client_secret=...
    (
        r'(?i)\b(password|passwd|client_secret|api[_-]?key|'
        r'access[_-]?token|refresh[_-]?token|secret_key)'
        r'(\s*[:=]\s*)(["\']?)[^\s,"\'}]+',
        r'\1\2\3[REDACTED]',
    ),
    # URLs containing embedded username/password credentials.
    (
        r'(?i)\b((?:mysql(?:\+\w+)?|amqps?|postgres(?:ql)?|redis)://)'
        r'[^/\s:@]+:[^@\s/]+@',
        r'\1[REDACTED]@',
    ),
    # Bearer tokens.
    (
        r'(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+',
        'Bearer [REDACTED]',
    ),
    # Common GitHub, OpenAI-style and AWS key patterns.
    (
        r'\b(?:sk-[A-Za-z0-9_-]{12,}|AKIA[A-Z0-9]{16})\b',
        '[REDACTED_KEY]',
    ),
]

for pattern, replacement in patterns:
    text = re.sub(pattern, replacement, text)

destination.write_text(text, encoding="utf-8")
print(f"Sanitized copy created: {destination}")
print("Review it manually before sharing.")
