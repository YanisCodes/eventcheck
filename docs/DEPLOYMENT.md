# Guide de déploiement (100 % gratuit, sans carte bancaire)

Ordre : **1. Base Neon → 2. Backend Render → 3. Frontend Vercel → 4. CORS → 5. Seed.**
Durée : ~20 minutes.

## Variables d'environnement

### Backend (Render)
| Variable | Exemple | Obligatoire |
|---|---|---|
| `DATABASE_URL` | `postgresql://user:pass@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require` | ✅ |
| `JWT_SECRET` | 32+ caractères aléatoires (généré par Render) | ✅ |
| `QR_SECRET` | 32+ caractères aléatoires, **différent** de JWT_SECRET (généré par Render) | ✅ |
| `CORS_ORIGINS` | `https://eventcheck.vercel.app,http://localhost:5173` | ✅ |
| `PYTHON_VERSION` | `3.12.8` | ✅ |
| `JWT_EXPIRE_MINUTES` | `120` | — |
| `WEATHER_TIMEOUT_SECONDS` | `3` | — |
| `WEATHER_CACHE_TTL_MINUTES` | `180` | — |

### Frontend (Vercel)
| Variable | Exemple |
|---|---|
| `VITE_API_URL` | `https://eventcheck-api.onrender.com` (sans `/` final) |

Générer un secret : `python -c "import secrets; print(secrets.token_urlsafe(48))"`

---

## 1. Base de données — Neon
1. Créer un compte sur <https://neon.tech> (connexion GitHub).
2. **New Project** → nom `eventcheck`, PostgreSQL 16, région **Europe (Frankfurt)**.
3. Copier la **connection string** (onglet *Connection Details*, mode *Pooled* décoché).
   Elle se termine par `?sslmode=require`. C'est votre `DATABASE_URL`.

> Alternative : Supabase → *Project Settings → Database → Connection string (URI)*.

## 2. Backend — Render
1. <https://render.com> → connexion GitHub.
2. **New + → Blueprint** → choisir le dépôt. Render lit `render.yaml` à la racine.
3. Renseigner les 2 variables demandées :
   - `DATABASE_URL` = la chaîne Neon ;
   - `CORS_ORIGINS` = `http://localhost:5173` pour l'instant (mis à jour à l'étape 4).
4. **Apply**. Le build installe `requirements.txt`, puis le démarrage exécute
   `alembic upgrade head` (création des tables) et lance Uvicorn.
5. Vérifier : `https://<service>.onrender.com/health` → `{"status":"ok"}` et
   `https://<service>.onrender.com/docs` → Swagger.

> Sans Blueprint : *New → Web Service*, Root Directory `backend`, Build `pip install -r requirements.txt`,
> Start `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`,
> Health Check Path `/health`, puis ajouter les variables à la main.

## 3. Frontend — Vercel
1. <https://vercel.com> → **Add New → Project** → importer le dépôt.
2. **Root Directory** : `frontend` · Framework : **Vite** (détecté).
3. *Environment Variables* : `VITE_API_URL` = URL Render.
4. **Deploy**. `vercel.json` réécrit toutes les routes vers `index.html` (routing React).

> Alternative Cloudflare Pages : build `npm run build`, output `dist`, même variable ;
> le fichier `public/_redirects` gère le routing SPA.

## 4. CORS
Render → service → **Environment** → `CORS_ORIGINS` =
`https://<votre-app>.vercel.app,http://localhost:5173` → **Save** (redéploiement auto).

## 5. Données de démonstration
Render gratuit n'a pas de shell : on lance le seed **depuis un PC** vers la base Neon.

```bash
cd backend
source .venv/bin/activate          # Windows : .venv\Scripts\activate
DATABASE_URL="<chaine Neon>" \
JWT_SECRET="nimporte-quelle-valeur-de-32-caracteres-min" \
QR_SECRET="une-autre-valeur-de-32-caracteres-minimum!" \
python -m app.seed --reset
```
(PowerShell : `$env:DATABASE_URL="..."` etc. sur des lignes séparées.)

Les QR codes sont signés à l'affichage avec le `QR_SECRET` **de Render** : les secrets
utilisés pour le seed n'ont aucune importance.

## 6. Avant la soutenance (checklist)
- [ ] Ouvrir `/health` **5 minutes avant** pour réveiller Render.
- [ ] Badge CI vert sur `main`.
- [ ] Relancer le seed : l'événement « Atelier CTF » démarre **1 h après** le seed (démo du scan).
- [ ] Tester le scan caméra sur un vrai téléphone (HTTPS Vercel requis pour la caméra).
- [ ] Comptes démo listés dans le README fonctionnels.

## Dépannage
| Symptôme | Cause probable | Correctif |
|---|---|---|
| Front : « Impossible de joindre le serveur » | `VITE_API_URL` faux ou CORS | vérifier l'URL (sans `/`), puis `CORS_ORIGINS` |
| Render : `JWT_SECRET doit être défini` | secret manquant / trop court | ajouter les variables (32+ caractères) |
| Render : `connection refused` / SSL | mauvaise chaîne Neon | utiliser l'URI avec `?sslmode=require` |
| 404 en rafraîchissant `/tickets` | rewrite SPA absent | vérifier `frontend/vercel.json` et Root Directory |
| Caméra refusée | page en HTTP | utiliser l'URL HTTPS Vercel, autoriser la caméra |
