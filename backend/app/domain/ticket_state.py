"""Machine à états d'un Billet (logique pure, sans BDD).

    VALIDE --scan à l'entrée--------------------> UTILISE   (terminal)
    VALIDE --annulation [avant début événement]--> ANNULE    (terminal)

Toute autre transition est interdite.
"""

from app.domain.enums import TicketStatus

ALLOWED_TRANSITIONS: dict[TicketStatus, frozenset[TicketStatus]] = {
    TicketStatus.VALIDE: frozenset({TicketStatus.UTILISE, TicketStatus.ANNULE}),
    TicketStatus.UTILISE: frozenset(),
    TicketStatus.ANNULE: frozenset(),
}


class IllegalTransitionError(Exception):
    def __init__(self, current: TicketStatus, target: TicketStatus):
        super().__init__(f"Transition interdite : {current} -> {target}")
        self.current = current
        self.target = target


def can_transition(current: TicketStatus, target: TicketStatus) -> bool:
    return target in ALLOWED_TRANSITIONS[TicketStatus(current)]


def assert_transition(current: TicketStatus, target: TicketStatus) -> None:
    if not can_transition(current, target):
        raise IllegalTransitionError(TicketStatus(current), TicketStatus(target))


def is_terminal(status: TicketStatus) -> bool:
    return not ALLOWED_TRANSITIONS[TicketStatus(status)]
