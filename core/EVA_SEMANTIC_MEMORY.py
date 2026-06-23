# EVA_SEMANTIC_MEMORY.py — Stub de compatibilidad
# EVA importa esto con: from EVA_SEMANTIC_MEMORY import SemanticMemory
# Si no existe, lo atrapa con try/except y sigue sin memoria semantica.
# Este stub permite que el import no falle en absoluto.

class SemanticMemory:
    def __init__(self, *args, **kwargs): pass
    def search(self, query: str, top_k: int = 5): return []
    def add(self, text: str, metadata: dict = None): pass
    def is_available(self) -> bool: return False
