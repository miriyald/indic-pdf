"""Compatibility entry point for Telugu line preparation."""
from reportlab.pdfbase.indic import TELUGU


def prepareTelugu(name, filename, lines):
    """Prepare a static Telugu TrueType font and matching encoded lines."""
    return TELUGU.prepare(name, filename, lines)
