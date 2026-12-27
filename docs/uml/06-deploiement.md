# 6. Diagramme de déploiement (avec composants)

Architecture réellement déployée, 100 % offres gratuites sans carte bancaire.

```mermaid
flowchart LR
    subgraph CLIENT["«device» Smartphone / PC"]
        BR["«execution env» Navigateur<br/>────────────<br/>SPA React 19 (Vite)<br/>• Zustand (authStore, serverStore)<br/>• html5-qrcode (caméra)<br/>• qrcode.react (billet)"]
    end

    subgraph VERCEL["«node» Vercel — CDN (Free)"]
        STATIC["«artifact» dist/<br/>index.html + assets JS/CSS<br/>vercel.json (rewrite SPA)"]
    end

    subgraph RENDER["«node» Render — Web Service (Free, Frankfurt)"]
        direction TB
        UV["«execution env» Python 3.12 · Uvicorn"]
        subgraph API["«component» FastAPI app"]
            direction TB
            RT["api/routes<br/>(auth, events, tickets, health)"]
            SV["services<br/>(booking, scan, event, weather, auth)"]
            DM["domain<br/>(qr_token HMAC, ticket_state,<br/>booking_rules, weather_rules)"]
            RP["repositories<br/>(SQLAlchemy 2)"]
            RT --> SV --> DM
            SV --> RP
        end
        UV --- API
    end

    subgraph NEON["«node» Neon — PostgreSQL 16 (Free)"]
        DB[("«database» eventcheck<br/>users · events · ticket_categories<br/>tickets · weather_cache<br/>alembic_version")]
    end

    subgraph METEO["«node» Open-Meteo (gratuit, sans clé)"]
        OM["«service» /v1/forecast"]
    end

    subgraph GH["«node» GitHub"]
        REPO["«artifact» dépôt public"]
        CI["GitHub Actions<br/>ruff · black · alembic check<br/>pytest + Postgres · ESLint · Prettier<br/>build · E2E Playwright"]
        REPO --> CI
    end

    BR -- "HTTPS GET (pages statiques)" --> STATIC
    BR -- "HTTPS / REST JSON<br/>Authorization: Bearer JWT<br/>CORS = URL Vercel" --> RT
    RP -- "TLS / protocole PostgreSQL<br/>psycopg 3, sslmode=require" --> DB
    SV -- "HTTPS GET<br/>timeout 3 s + cache BDD 3 h" --> OM
    REPO -. "push main → build auto" .-> STATIC
    REPO -. "push main → autoDeploy<br/>alembic upgrade head" .-> UV
```

## Contraintes de l'hébergement gratuit et réponses apportées

| Contrainte | Réponse dans le projet |
|---|---|
| Render s'endort après 15 min (~30 s de réveil) | `GET /health` sans BDD, ping au chargement de l'app, bandeau « Le serveur se réveille » après 3 s (`ColdStartBanner`) |
| Disque Render éphémère | aucun fichier uploadé : le QR est **généré à la volée** côté client à partir du jeton |
| Base Render gratuite supprimée à 30 jours | PostgreSQL sur **Neon** (persistant) |
| Neon coupe les connexions inactives | `pool_pre_ping=True` dans `core/database.py` |
| Pas de cron gratuit | aucune tâche planifiée nécessaire (cache météo invalidé par TTL à la lecture) |
