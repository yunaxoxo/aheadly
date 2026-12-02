"""The history-indexed target predictor (foresight_core/src/predictor.rs)."""

from __future__ import annotations

import pytest

from tests.helpers import call_or_skip

A, B, C, D, E = 11, 22, 33, 44, 55


def trained(native, sequence: list[int], rounds: int = 8):
    p = call_or_skip(native.Predictor)
    history: list[int] = []
    for _ in range(rounds):
        for target in sequence:
            call_or_skip(p.update, history, target)
            history = (history + [target])[-8:]
    return p, history


def test_geometry_is_validated(native) -> None:
    for bad in (
        {"history_lengths": []},
        {"history_lengths": [2, 1]},
        {"table_bits": 0},
        {"tag_bits": 33},
        {"max_confidence": 0},
    ):
        with pytest.raises(ValueError):
            native.Predictor(**bad)


def test_empty_predictor_predicts_nothing(native) -> None:
    p = call_or_skip(native.Predictor)
    assert call_or_skip(p.predict, [], 3) == []


def test_learns_a_cycle(native) -> None:
    p, history = trained(native, [A, B, C])
    assert history[-1] == C
    assert call_or_skip(p.predict, history, 1)[0][0] == A


def test_longer_history_disambiguates(native) -> None:
    # After B comes C if A preceded it, E if D preceded it: one call of history is not enough.
    p, _ = trained(native, [A, B, C, D, B, E])
    assert call_or_skip(p.predict, [A, B], 1)[0][0] == C
    assert p.predict([D, B], 1)[0][0] == E


def test_predict_is_pure_and_bounded(native) -> None:
    p, history = trained(native, [A, B, C, D])
    first = call_or_skip(p.predict, history, 3)
    assert first == p.predict(history, 3)
    assert len(first) <= 3
    assert len({t for t, _ in first}) == len(first)
    assert [c for _, c in first] == sorted((c for _, c in first), reverse=True)


def test_one_surprise_does_not_erase_a_pattern(native) -> None:
    p, history = trained(native, [A, B, C], rounds=12)
    call_or_skip(p.update, history, E)  # once, A did not follow
    assert p.predict(history, 1)[0][0] == A
