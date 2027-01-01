# Rapport de Sprint 1 — Semaines 1 et 2

**Période** : samedi 19 décembre 2026 → mardi 29 décembre 2026
**Équipe** : Zinou (membre A, `Zineddinebmz`) · Yanis (membre B, `YanisCodes`) · Anir (membre C, `anirbhll-maker`)

## 1. Objectifs du sprint
- Jalon S1 : dépôt initialisé, Kanban structuré, premier jet des 6 diagrammes UML commité.
- Socle technique : FastAPI en couches, modèles + migration Alembic, JWT + bcrypt, CI GitHub Actions.
- Cœur métier : création d'événement avec catégories, **réservation atomique** sans surbooking,
  génération du **QR signé HMAC**.
- Frontend : authentification, liste et fiche d'événement, réservation, page billet.

## 2. Tâches accomplies

| Membre | Tâches (tickets Kanban / PR) |
|---|---|
| Zinou | Ouverture de la PR #44 (#11 événements + réservation atomique). |
| Yanis | PR 01 (dépôt, règles de contribution, protection de `main`, Kanban, 27 tickets) puis #29 squelette FastAPI (#2), #30 squelette React (#3), #31 modèles + migration (#4), #32 CI (#5), #33 machine à états + règles de réservation (#6), #34 QR signé HMAC (#7), #41 UML v1 (#8), #42 authentification JWT + RBAC + anti brute-force (#9), #43 connexion / inscription (#10), commits et relecture de #44 (#11), #48 liste et fiche des événements (#12), #49 billets et QR code (#13), #50 données de démonstration (#14), ce rapport (#15). |
| Anir | PR #28 : un premier squelette React, non retenu (voir obstacles), remplacé par #30. |

**Indicateurs** : 15 tickets terminés / 15 planifiés · 14 PR fusionnées (PR 01 comprise, poussée directement sur `main` avant sa protection) · CI : verte sur `main` et sur chaque PR fusionnée.

## 3. Obstacles rencontrés
- **Installation du frontend sous Windows** : le `package-lock.json` initial ne contenait que les modules natifs Linux de Vite, Tailwind et LightningCSS. `npm ci` puis `vite build` échouaient sous Windows. Nous l'avons régénéré (commit `fix(front)` de #30) sans changer aucune version ; la CI sous Linux (Node 22) passe aussi.
- **Encodage du terminal Windows** : le script de seed plantait à l'affichage d'un emoji (console en cp1252). Solution : `PYTHONUTF8=1` dans l'environnement de chacun.
- **Disponibilité pendant les vacances** : les relectures croisées prévues n'ont pas été faites à temps. Pour tenir le planning, la plupart des PR ont été fusionnées par le propriétaire du dépôt sans relecture ; seule #44 a été approuvée. La CI verte reste obligatoire pour fusionner sur `main`.
- **Squelette React en double** : la PR #28 avait une structure différente de celle attendue par les pages suivantes (stores, textes, barre de navigation). Elle a été remplacée par #30.
- **Mises à jour Dependabot** (#35 à #47) : elles modifient `requirements-dev.txt`, `package.json` et le workflow de CI, que d'autres PR prévues modifient aussi. Nous les gardons ouvertes jusqu'à la fin du sprint 2 pour éviter les conflits.

## 4. Changement de cap et leçons apprises *(section obligatoire)*
- **Changement de cap** : la première réunion d'évaluation ayant été fixée au lundi 4 janvier, nous avons resserré le planning. Certaines journées ont été doublées pendant les vacances pour que tout le MVP (réservation, scanner, tableau de bord, formulaire d'événement, météo) soit fusionné le 3 janvier.
- **Changement de cap** : faute de relecteurs disponibles, la protection de `main` exige désormais la CI verte (lint, migrations, tests, build) en plus de l'approbation. Elle sert de garde-fou minimal quand une relecture manque.
- **Leçon** : tester l'installation sur les systèmes de toute l'équipe dès la première PR. Le problème du lockfile n'apparaissait pas sous Linux.
- **Leçon** : répartir le travail ne suffit pas, il faut vérifier tôt que chacun a les outils et le dépôt en place. Le sprint 2 commence par une remise à jour de chaque poste.

## 5. Objectifs du Sprint 2
- Scanner QR (caméra + saisie manuelle), anti double-scan.
- Tableau de bord organisateur, billets Staff, annulation.
- Intégration Open-Meteo (cache + repli), cold start, déploiement Vercel/Render/Neon.
- Finalisation UML fidèle au code, ADR, README, tests d'intégration.
