# Règles de contribution

## Flux de travail (GitHub Flow)
1. Prendre un ticket dans le Kanban → colonne **En cours**, s'assigner.
2. Créer une branche depuis `main` à jour :
   ```bash
   git switch main && git pull
   git switch -c feat/atomic-booking
   ```
3. Committer **petit et souvent** (un commit = une étape qui compile).
4. Pousser et ouvrir une **Pull Request** vers `main` (le template se remplit tout seul),
   ticket → colonne **En revue**.
5. **Au moins un autre membre relit et approuve**. On ne fusionne jamais sa propre PR sans revue.
6. CI verte → **Squash and merge** ou **Merge commit** → supprimer la branche → ticket **Terminé**.

`main` doit toujours être déployable (Render et Vercel redéploient à chaque push sur `main`).

## Nommage des branches
| Préfixe | Usage | Exemple |
|---|---|---|
| `feat/` | fonctionnalité | `feat/qr-hmac` |
| `fix/` | correction | `fix/scan-timezone` |
| `test/` | tests uniquement | `test/concurrency-pg` |
| `docs/` | docs / UML | `docs/uml-sequence` |
| `ci/`, `chore/` | CI, config, déploiement | `ci/e2e-job` |

## Messages de commit — Conventional Commits
```
<type>(<portée>): <résumé à l'impératif, < 72 caractères>

<corps optionnel : pourquoi, pas comment>

Refs #12
```
Types : `feat`, `fix`, `test`, `docs`, `refactor`, `style`, `ci`, `chore`, `perf`.
Portées : `api`, `booking`, `scan`, `auth`, `weather`, `db`, `front`, `scanner`, `uml`, `ci`…

Exemples :
```
feat(booking): réservation atomique avec UPDATE conditionnel sur le stock
fix(scan): afficher l'heure du premier scan en heure d'Alger
test(booking): prouver l'absence de surbooking avec 20 threads
docs(uml): diagramme d'états du billet
```

## Avant de pousser
```bash
# backend
cd backend && ruff check . && black --check . && pytest
# frontend
cd frontend && npm run lint && npm run format:check && npm run build
```
Ou une fois pour toutes : `pip install pre-commit && pre-commit install`.

## Relecture d'une PR (checklist du relecteur)
- La logique métier est dans `services/` ou `domain/`, pas dans les routes.
- Les droits sont vérifiés côté serveur (rôle **et** propriétaire de la ressource).
- Les cas d'erreur renvoient le bon statut (400/401/403/404/409/422) et un `code`.
- Un test couvre le changement.
- Commenter avec des questions précises ; approuver seulement si on comprend le code
  (c'est aussi ce qui prépare l'audit de code individuel).
