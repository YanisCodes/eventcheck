# 4. Diagramme d'états-transitions — cycle de vie d'un Billet

Code : `backend/app/domain/ticket_state.py` (`ALLOWED_TRANSITIONS`) et les UPDATE
conditionnels de `backend/app/repositories/ticket_repository.py`.

```mermaid
stateDiagram-v2
    direction LR

    [*] --> VALIDE : reserver(categorie)<br/>[publié ∧ non commencé ∧ stock > 0<br/>∧ aucun billet actif ∧ règle Staff/Étudiant]<br/>/ sold += 1, code = uuid4

    VALIDE --> UTILISE : scanner(token)<br/>[signature HMAC valide<br/>∧ bon événement ∧ organisateur propriétaire]<br/>/ used_at = now, scanned_by = organisateur

    VALIDE --> ANNULE : annuler()<br/>[titulaire ∧ now < starts_at]<br/>/ cancelled_at = now, sold -= 1

    UTILISE --> [*]
    ANNULE --> [*]

    note right of VALIDE
        Seul état où le QR est renvoyé
        par l'API (qr_token ≠ null).
    end note

    note right of UTILISE
        Terminal. Un nouveau scan est REFUSÉ :
        409 ALREADY_USED « Déjà scanné à HH:MM ».
        Annulation interdite (409 ILLEGAL_TRANSITION).
    end note

    note right of ANNULE
        Terminal. Scan refusé : 409 CANCELLED.
        La place est remise en vente et l'index
        unique partiel permet de re-réserver.
    end note
```

## Table des transitions

| Depuis \ Vers | VALIDE | UTILISE | ANNULE |
|---|---|---|---|
| **(création)** | ✅ `POST /events/{id}/tickets` | ❌ | ❌ |
| **VALIDE** | ❌ | ✅ `POST /events/{id}/scan` | ✅ `POST /tickets/{id}/cancel` |
| **UTILISE** | ❌ | ❌ 409 `ALREADY_USED` | ❌ 409 `ILLEGAL_TRANSITION` |
| **ANNULE** | ❌ | ❌ 409 `CANCELLED` | ❌ 409 `ILLEGAL_TRANSITION` |

Testé par `tests/unit/test_ticket_state.py` (8 cas) et `tests/integration/test_scan_api.py`.
