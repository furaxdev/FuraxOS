# furaxos-api

Backend des comptes FuraxOS (inscription, connexion, clé Pro, machines) — Python stdlib, zéro dépendance.
Déployé sur Render (`render.yaml`) : `python server.py` écoute sur `0.0.0.0:$PORT`.

## Routes

| méthode | route | corps | réponse |
|---|---|---|---|
| GET | `/` | — | `{service,ok,time}` |
| POST | `/api/signup` | `{name,email,password}` | `201 {token,user}` |
| POST | `/api/login` | `{email,password}` | `200 {token,user}` |
| POST | `/api/logout` | Bearer | `{ok}` |
| GET | `/api/me` | Bearer | `{user}` |
| POST | `/api/pro` | Bearer + `{key}` | `{user}` |
| GET | `/api/machines` | Bearer | `{machines}` |

Mots de passe : PBKDF2-SHA256 (150 000 itérations + sel). Stockage SQLite (`FURAX_DB`, éphémère sur le plan free).
Clé Pro : format `FX1-XXXX-XXXX-CCCC`, checksum sha256 vérifié hors ligne.
