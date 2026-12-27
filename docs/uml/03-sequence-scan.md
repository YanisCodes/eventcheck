# 3. Diagramme de séquence — scan du QR Code à l'entrée

Flux critique : **vérification HMAC + passage atomique `VALIDE → UTILISE`**.
Code : `ScannerPage.jsx` → `POST /events/{id}/scan` (`api/routes/events.py`) →
`services/scan_service.py` → `domain/qr_token.py` + `repositories/ticket_repository.py`.

```mermaid
sequenceDiagram
    autonumber
    actor O as Organisateur
    participant F as Frontend<br/>ScannerPage (React)
    participant A as API FastAPI<br/>deps.require_organizer
    participant S as scan_service
    participant Q as domain.qr_token
    participant R as ticket_repository
    participant DB as PostgreSQL (Neon)

    O->>F: Présente le QR du participant à la caméra
    F->>F: html5-qrcode décode "EC1.<payload>.<signature>"<br/>pause de la caméra (busyRef)
    F->>A: POST /events/{id}/scan {token}<br/>Authorization: Bearer JWT

    A->>A: Décoder JWT + vérifier rôle ORGANIZER
    alt JWT absent / invalide
        A-->>F: 401 NOT_AUTHENTICATED
    else rôle PARTICIPANT
        A-->>F: 403 WRONG_ROLE
    end

    A->>S: scan(organizer, event_id, token)
    S->>DB: SELECT event (+ catégories)
    alt événement inexistant
        S-->>F: 404 NOT_FOUND
    else organisateur ≠ propriétaire
        S-->>F: 403 FORBIDDEN
    end

    S->>Q: verify_ticket(token, QR_SECRET)
    Q->>Q: HMAC-SHA256 recalculé<br/>hmac.compare_digest (temps constant)
    alt signature invalide / format inconnu
        Q-->>S: InvalidQrTokenError
        S-->>F: 422 INVALID_SIGNATURE
    end
    Q-->>S: QrPayload(ticket_code, event_id)

    opt event_id du QR ≠ événement scanné
        S-->>F: 422 WRONG_EVENT
    end

    S->>R: get_by_code(ticket_code)
    R->>DB: SELECT ticket JOIN user, category
    opt billet introuvable
        S-->>F: 404 UNKNOWN_TICKET
    end

    S->>R: mark_used(ticket_id, now, scanner_id)
    R->>DB: UPDATE tickets SET status='UTILISE', used_at=now<br/>WHERE id=:id AND status='VALIDE' RETURNING id
    Note over R,DB: Verrou de ligne : si 2 portes scannent<br/>le même billet en même temps,<br/>une seule obtient 1 ligne.

    alt 1 ligne modifiée (billet était VALIDE)
        S->>DB: COMMIT
        S-->>A: ScanOut(result=OK, holder_name, category_label, used_at)
        A-->>F: 200 OK
        F-->>O: Écran VERT « Accès autorisé — Nom — Catégorie »
    else 0 ligne (déjà UTILISE)
        S->>DB: ROLLBACK puis relecture du billet
        S-->>F: 409 ALREADY_USED « Déjà scanné à HH:MM » (+ holder_name)
        F-->>O: Écran ROUGE « Déjà scanné à HH:MM »
    else 0 ligne (ANNULE)
        S-->>F: 409 CANCELLED
        F-->>O: Écran ROUGE « Billet annulé »
    end

    F->>F: Vibration + reprise auto de la caméra après 3,5 s
```
