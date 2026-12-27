# 5. Diagramme d'activité — réservation anti-surbooking + signature du QR

Code : `backend/app/services/booking_service.py::book()`,
`domain/booking_rules.py::check_booking_allowed()`,
`repositories/ticket_repository.py::reserve_seat()`, `domain/qr_token.py::sign_ticket()`.

```mermaid
flowchart TD
    A([Début : POST /events/id/tickets<br/>category_id]) --> B{Événement existe ?}
    B -- non --> E404([404 NOT_FOUND])
    B -- oui --> C{Catégorie appartient<br/>à l'événement ?}
    C -- non --> E404
    C -- oui --> D{Événement publié ?}
    D -- non --> E404b([404 NOT_PUBLISHED])
    D -- oui --> E{starts_at > maintenant ?}
    E -- non --> E409a([409 EVENT_STARTED])
    E -- oui --> F{Catégorie STAFF<br/>sans invitation ?}
    F -- oui --> E403a([403 STAFF_ONLY])
    F -- non --> G{Catégorie ETUDIANT<br/>et email non universitaire ?}
    G -- oui --> E403b([403 STUDENT_EMAIL_REQUIRED])
    G -- non --> H{Billet actif déjà existant ?<br/>chemin rapide}
    H -- oui --> E409b([409 ALREADY_HAS_TICKET])
    H -- non --> T

    subgraph TX[Transaction SQL unique]
        T[BEGIN] --> U["UPDATE ticket_categories<br/>SET sold = sold + 1<br/>WHERE id = :id AND sold &lt; quota<br/>RETURNING id"]
        U --> V{1 ligne modifiée ?}
        V -- non --> RB1[ROLLBACK]
        V -- oui --> W["INSERT INTO tickets<br/>(status = VALIDE, code = uuid4)"]
        W --> X{Violation de<br/>uq_ticket_user_event_active ?}
        X -- oui --> RB2[ROLLBACK<br/>stock restauré]
        X -- non --> CM[COMMIT]
    end

    RB1 --> E409c([409 SOLD_OUT])
    RB2 --> E409b
    CM --> S1["payload = {tid: code, eid: event_id}"]
    S1 --> S2["body = 'EC1.' + base64url(payload)"]
    S2 --> S3["signature = HMAC-SHA256(QR_SECRET, body)"]
    S3 --> S4([201 Created<br/>TicketOut + qr_token = body.signature])
```

## Pourquoi c'est sûr en concurrence

1. **Le test du stock et l'écriture sont une seule instruction SQL** : PostgreSQL pose un
   verrou de ligne ; une 2e transaction concurrente attend, puis réévalue `sold < quota`
   sur la valeur committée → 0 ligne → `SOLD_OUT`.
2. **Défense en profondeur** : même si le code était faux, `CHECK (sold <= quota)` ferait
   échouer la transaction.
3. **Double clic du même utilisateur** : l'index unique partiel rejette le 2e INSERT, le
   `ROLLBACK` annule aussi le `sold + 1` de cette transaction.

Prouvé par `tests/integration/test_concurrency_pg.py` (20 threads simultanés, quota 5 →
exactement 5 billets ; 10 clics simultanés du même utilisateur → exactement 1 billet).
