# BookWorld – Pipeline de données et API


## 1. Installation

Prérequis : Python 3.12 ou plus récent, et le fichier des ventes `sales_raw.csv` à placer
à la racine du projet. Ce fichier contient des données personnelles (nom et prénom des clients) :
il n'est pas publié dans ce dépôt.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```


## 2. Exécuter le pipeline

```bash
python pipeline.py
```

Le pipeline a besoin d'une connexion Internet (scraping et taux de change).
Il crée ou remplace la base `bookworld_final.db`, qui contient 5 tables :
`fact_sales`, `dim_books`, `dim_countries`, `dim_channels` et `sales_by_country`.

## 3. Configurer le token

L'accès aux données de l'API est protégé par un token : une clé secrète que le client doit fournir
à chaque requête. Pour des raisons de sécurité, ce token n'est pas inclus dans le dépôt
(le fichier `.env` est exclu par le `.gitignore`).

Chaque utilisateur définit donc son propre token dans un fichier `.env`, placé à la racine du projet :

```text
API_TOKEN=votre_token_secret
```

Au démarrage, l'API lit cette valeur. Toute requête vers `/sales-by-country` doit ensuite présenter
le même token dans l'en-tête `X-API-Token` (voir section 4).

## 4. Lancer l'API

```bash
uvicorn api:app --reload
```

L'API est disponible sur `http://127.0.0.1:8000`.
La documentation interactive (Swagger) est sur `http://127.0.0.1:8000/docs`.

| Endpoint | Token | Description |
|---|---|---|
| `GET /health` | non | Vérifie que l'API fonctionne : `{"status": "ok"}` |
| `GET /sales-by-country` | oui | Renvoie le CA agrégé par pays (8 pays) |

Le token est envoyé dans l'en-tête HTTP `X-API-Token` :

```bash
curl -H "X-API-Token: votre_token_secret" http://127.0.0.1:8000/sales-by-country
```

Codes de réponse :
- `200` : succès ;
- `401` : token absent ou invalide ;
- `500` : token non configuré sur le serveur (fichier `.env` absent) ;
- `503` : base introuvable (lancer d'abord `pipeline.py`).

## 5. Principaux fichiers

| Fichier | Rôle |
|---|---|
| `pipeline.py` | Pipeline complet : extraction, transformation, chargement |
| `api.py` | API REST (FastAPI) protégée par token |
| `queries.sql` | Requêtes SQL d'extraction utilisées dans le pipeline |
| `schema_final.sql` | Structure de la base finale (tables et clés) |
| `capture_schema.png` | Schéma relationnel de la base finale |
| `schema_relation.drawio` | Fichier source du schéma |
| `sales_raw.csv` | Source : ventes brutes (non publiée, contient des données personnelles) |
| `bookworld_reference.db` | Source : référentiel pays et canaux |
| `bookworld_final.db` | Base finale produite par le pipeline |
| `requirements.txt` | Dépendances Python |

## Schéma de la base finale

![Schéma de la base finale](capture_schema.png)