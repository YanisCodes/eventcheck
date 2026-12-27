# 1. Diagramme de cas d'utilisation — périmètre du MVP

> Mermaid n'a pas de syntaxe « use case » native : les acteurs sont des rectangles arrondis,
> les cas d'utilisation des ovales, la frontière du système un sous-graphe.

```mermaid
flowchart LR
    V([👤 Visiteur])
    P([🎓 Participant])
    O([📣 Organisateur])
    M([☁️ Open-Meteo<br/>système externe])

    P -. hérite de .-> V

    subgraph SYS[Système EventCheck]
        direction TB
        UC1((Consulter / rechercher<br/>les événements))
        UC2((S'inscrire / se connecter))
        UC3((Voir la météo<br/>d'un événement extérieur))

        UC4((Réserver un billet))
        UC4a((Vérifier le stock<br/>de façon atomique))
        UC4b((Tarif Étudiant :<br/>email universitaire))
        UC5((Afficher son billet<br/>QR signé))
        UC6((Annuler son billet))

        UC7((Créer / modifier /<br/>publier un événement))
        UC8((Attribuer un billet Staff))
        UC9((Consulter participants<br/>et statistiques))
        UC10((Scanner un billet<br/>à l'entrée))
        UC10a((Vérifier la signature HMAC))
    end

    V --- UC1
    V --- UC2
    V --- UC3
    UC3 --- M

    P --- UC4
    P --- UC5
    P --- UC6
    UC4 -. include .-> UC4a
    UC4b -. extend .-> UC4

    O --- UC7
    O --- UC8
    O --- UC9
    O --- UC10
    UC8 -. include .-> UC4a
    UC10 -. include .-> UC10a
```

| Acteur | Rôle dans le code (`UserRole`) | Droits principaux |
|---|---|---|
| Visiteur | non authentifié | `GET /events`, `GET /events/{id}`, `/weather`, `/auth/*` |
| Participant | `PARTICIPANT` | + réserver, voir/annuler **ses** billets (`/tickets/*`) |
| Organisateur | `ORGANIZER` | + CRUD de **ses** événements, Staff, participants, scan |
| Open-Meteo | — | fournit la prévision journalière (appel sortant du backend) |

**Hors périmètre MVP** : paiement en ligne, envoi d'emails, multi-organisateurs par événement.
