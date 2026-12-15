import os                                        
import sqlite3                                   
import pandas as pd                              
from dotenv import load_dotenv                  
from fastapi import FastAPI, Header, HTTPException, Depends

load_dotenv()                                    # Lit le .env et met API_TOKEN en mémoire
API_TOKEN = os.getenv("API_TOKEN")               # Récupère la valeur du token
DB_PATH = "bookworld_final.db"                   # Chemin de la base finale

app = FastAPI(title="BookWorld API")             # Crée l'application


def verify_token(x_api_token: str | None = Header(default=None)):   # Lit l'en-tête X-API-Token
    if not API_TOKEN:                                                # Aucun token configuré côté serveur (.env absent ou vide)
        raise HTTPException(status_code=500, detail="Token API non configuré sur le serveur")
    if x_api_token != API_TOKEN:                                     # Token absent ou faux
        raise HTTPException(status_code=401, detail="Token invalide ou manquant")


@app.get("/health")                              # Route publique : pas de token
def health():
    return {"status": "ok"}


@app.get("/sales-by-country", dependencies=[Depends(verify_token)])  # Vérifie le token avant d'exécuter la route
def sales_by_country():
    if not os.path.exists(DB_PATH):                                  # Base absente : on ne laisse pas SQLite en créer une vide
        raise HTTPException(status_code=503, detail="Base de données introuvable : lancer d'abord pipeline.py")
    con = sqlite3.connect(DB_PATH)                                   # Ouvre la connexion
    df = pd.read_sql("SELECT * FROM sales_by_country", con)          # Lit la requete qui affiche la table
    con.close()                                                      # Ferme la connexion
    return df.to_dict(orient="records")                              # Une liste de dictionnaires, un par pays