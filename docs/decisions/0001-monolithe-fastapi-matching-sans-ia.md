# 0001. Monolithe FastAPI et matching sans IA
Date : 2026-12-10 · Statut : acceptée

## Contexte
Budget minimal, un seul développeur, public de chercheurs d'emploi au Sénégal sur mobile. Les offres sont dispersées sur plusieurs sites.

## Décision
- Un monolithe Python/FastAPI, PostgreSQL (Supabase envisagé), site Next.js en PWA. Pas de n8n, microservices, Redis ni Kubernetes.
- Matching par dictionnaire de métiers et règles (`backend/jobbip/matching.py`), sans IA.
- Groq gratuit seulement pour les annonces que le code ne comprend pas, avec quotas stricts, et jamais de donnée personnelle envoyée.
- Bip à partir de 70 %, un message par jour maximum, mail puis WhatsApp (API officielle Meta).

## Conséquences
Coût quasi nul et comportement explicable (« ce que tu as / ce qui te manque »). Le dictionnaire doit être enrichi au fil du temps ; Groq aide à le faire.
