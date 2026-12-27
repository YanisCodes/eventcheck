# 2. Diagramme de classes — modèle de données persisté

Source de vérité : `backend/app/models/*.py` (SQLAlchemy) et la migration
`backend/alembic/versions/0001_initial_schema.py`. Les méthodes indiquées sont
implémentées comme fonctions pures dans `backend/app/domain/`.

```mermaid
classDiagram
    direction LR

    class UserRole {
        <<enumeration>>
        ORGANIZER
        PARTICIPANT
    }
    class CategoryType {
        <<enumeration>>
        STANDARD
        ETUDIANT
        STAFF
    }
    class TicketStatus {
        <<enumeration>>
        VALIDE
        UTILISE
        ANNULE
    }

    class User {
        +int id
        +str email  «unique, index»
        +str full_name
        +str password_hash  «bcrypt»
        +UserRole role
        +datetime created_at
    }

    class Event {
        +int id
        +int organizer_id  «FK, index»
        +str title
        +str description
        +str location_name
        +float? latitude
        +float? longitude
        +bool is_outdoor
        +bool is_published  «index»
        +datetime starts_at  «index»
        +datetime ends_at
        +datetime created_at
        +is_weather_eligible(now) bool
    }

    class TicketCategory {
        +int id
        +int event_id  «FK, index»
        +CategoryType type
        +str label
        +Decimal price
        +int quota
        +int sold
        +remaining() int
    }

    class Ticket {
        +int id
        +str code  «unique, uuid4 hex»
        +int event_id  «FK, index»
        +int category_id  «FK, index»
        +int user_id  «FK, index»
        +TicketStatus status
        +Decimal price_paid
        +datetime created_at
        +datetime? used_at
        +int? scanned_by_id  «FK, index»
        +datetime? cancelled_at
        +qr_token(secret) str
        +can_transition(target) bool
    }

    class WeatherCache {
        +int id
        +str key  «unique : lat:lon:jour»
        +JSON payload
        +datetime fetched_at
    }

    User "1" --> "0..*" Event : organise
    Event "1" *-- "1..3" TicketCategory : propose
    TicketCategory "1" --> "0..*" Ticket : alloue
    Event "1" --> "0..*" Ticket : concerne
    User "1" --> "0..*" Ticket : possède
    User "0..1" --> "0..*" Ticket : a scanné

    User ..> UserRole
    TicketCategory ..> CategoryType
    Ticket ..> TicketStatus
```

## Contraintes d'intégrité (garanties par PostgreSQL, pas seulement par le code)

| Contrainte | Table | Rôle métier |
|---|---|---|
| `ck_category_stock` : `sold >= 0 AND sold <= quota` | ticket_categories | **zéro surbooking** même en cas de bug applicatif |
| `uq_category_event_type` (`event_id`, `type`) | ticket_categories | une seule catégorie de chaque type par événement |
| `uq_ticket_user_event_active` (`user_id`, `event_id`) **WHERE status <> 'ANNULE'** | tickets | **1 billet actif par utilisateur et par événement** (index unique partiel : re-réservation possible après annulation) |
| `ck_event_dates` : `ends_at > starts_at` | events | cohérence temporelle |
| CHECK sur `role`, `type`, `status` (enums) | toutes | aucune valeur hors machine à états |
| `ix_tickets_event_status` (`event_id`, `status`) | tickets | statistiques « entrées scannées » (GROUP BY) |
