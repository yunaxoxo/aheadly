# Type stub for the Rust extension (foresight_core/src/lib.rs). Keep in step with it.

class Predictor:
    def __init__(
        self,
        history_lengths: list[int] = ...,
        table_bits: int = 10,
        tag_bits: int = 12,
        max_confidence: int = 7,
    ) -> None: ...
    def predict(self, history: list[int], k: int) -> list[tuple[int, int]]:
        """Up to k (target, confidence) pairs, most confident first."""
    def update(self, history: list[int], actual: int) -> None: ...
