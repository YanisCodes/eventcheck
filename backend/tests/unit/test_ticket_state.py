import pytest

from app.domain.enums import TicketStatus as S
from app.domain.ticket_state import (
    IllegalTransitionError,
    assert_transition,
    can_transition,
    is_terminal,
)


@pytest.mark.parametrize(
    ("current", "target", "allowed"),
    [
        (S.VALIDE, S.UTILISE, True),
        (S.VALIDE, S.ANNULE, True),
        (S.UTILISE, S.VALIDE, False),  # pas de "dé-scan"
        (S.UTILISE, S.UTILISE, False),  # double scan interdit
        (S.UTILISE, S.ANNULE, False),
        (S.ANNULE, S.VALIDE, False),
        (S.ANNULE, S.UTILISE, False),  # billet annulé : jamais d'accès
        (S.VALIDE, S.VALIDE, False),
    ],
)
def test_transitions(current, target, allowed):
    assert can_transition(current, target) is allowed


def test_assert_transition_raises_on_illegal_move():
    with pytest.raises(IllegalTransitionError):
        assert_transition(S.UTILISE, S.UTILISE)


def test_terminal_states():
    assert not is_terminal(S.VALIDE)
    assert is_terminal(S.UTILISE)
    assert is_terminal(S.ANNULE)
