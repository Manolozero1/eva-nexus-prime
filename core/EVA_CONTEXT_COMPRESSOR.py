# EVA_CONTEXT_COMPRESSOR.py — Stub de compatibilidad
class ContextCompressor:
    def __init__(self, *args, **kwargs): pass
    def compress(self, messages: list, max_chars: int = 14000) -> list: return messages
    def is_available(self) -> bool: return False
