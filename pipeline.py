# === IMPORTS : les bibliothèques dont le pipeline a besoin ===
import sqlite3          
import pandas as pd    
import requests 
from bs4 import BeautifulSoup


# === EXTRACTION 1 : les ventes (fichier CSV) ===
def extract_sales(path):                  # path = chemin du fichier CSV, passé en paramètre
    df = pd.read_csv(path)                # Lit le CSV et le transforme en DataFrame
    print(f"Ventes chargées : {df.shape[0]} lignes, {df.shape[1]} colonnes")  # Contrôle : shape[0] = lignes, shape[1] = colonnes
    return df                             # Renvoie les données 


# === EXTRACTION 2 : Requêtes (base SQLite) ===
# == Extraction pays ==

def extract_countries(db_path):           # db_path = chemin de la base .db, passé en paramètre
    con = sqlite3.connect(db_path)        # 1. Ouvre la connexion à la base
    df = pd.read_sql("SELECT country_code, country_name, currency_code, vat_rate, region FROM countries;", con)  # Requête 2 de queries.sql (enrichissement)
    con.close()                           # 3. Ferme la connexion 
    print(f"Pays chargés : {df.shape[0]} lignes")     # Contrôle : nombre de pays chargés
    return df                             # Renvoie le data frame 

# == Extraction canaux ==

def extract_channels(db_path):              # db_path = chemin de la base .db, passé en paramètre
    con = sqlite3.connect(db_path)               # Ouvre la connexion à la base
    df = pd.read_sql("SELECT channel_code , channel_name , acquisition_cost_gbp FROM channels WHERE is_active=1 ;",con) # Requête 1 de queries.sql (filtre)
    con.close()                                 # Ferme la connexion
    print(f"Canaux chargés : {df.shape[0]} lignes")
    return df                                       # Renvoie le data frame

# === EXTRACTION 3 : le taux de change GBP → EUR (API Frankfurter) ===

def extract_rate():
    url = "https://api.frankfurter.dev/v1/latest?from=GBP&to=EUR"  # L'adresse de l'API
    try:                                           # On ESSAIE de récupérer le taux
        response = requests.get(url, timeout=10)   # Demande à l'API ; abandonne au bout de 10 secondes
        response.raise_for_status()                # S'assurer d'avoir une réponse code 200
        data = response.json()                     # Transforme la réponse JSON en dictionnaire Python
        rate = data["rates"]["EUR"]                # Ouvre "rates", puis "EUR"
    except requests.exceptions.RequestException as e:  # Si problème de connexion 
        raise RuntimeError(f"API Frankfurter injoignable : {e}")
    except KeyError:                               # Si la réponse ne contient pas "rates" ou "EUR"
        raise RuntimeError("Réponse de l'API inattendue : taux EUR introuvable")
    print(f"Taux GBP → EUR : {rate} (date : {data['date']})")  # Contrôle : le taux et sa date
    return rate                                    # Renvoie le taux pour la conversion 

# === EXTRACTION 4 : les prix avec le scrapping

def extract_price() :
    url= "https://books.toscrape.com/"                             # Url à scraper
    try:                                                           
                                                                  
        response=requests.get(url,timeout=10)                      # Essaie de se connecter à l'url
        response.raise_for_status()                                # S'assure d'avoir le bon status code
    except requests.exceptions.RequestException as e:              # Si l'URL est injoignable
        raise RuntimeError(f"Site books.toscrape.com injoignable : {e}") # Renvoie alors le message d'erreur stocké dans la variable e
    soup = BeautifulSoup(response.content,"html.parser")           # Stocke le HTML de la page dans soup
    articles = soup.find_all("article", class_="product_pod")      # Récupère le bloc des livres
    livres=[]                                                      # Création d'une liste vide
    for article in articles:                                       # Parcourt le bloc des livres
        titre = article.find("h3").find("a").get("title")          # Récupère le titre
        prix = article.find("p", class_="price_color").get_text()  # Récupère le prix
        livres.append({"book_name": titre, "price_gbp": prix})     # Stock le titre et le prix associé dans la liste sous forme de dictionnaire

    df = pd.DataFrame(livres)                                      # Transforme la liste de dictionnaires en Data Frame
    df["price_gbp"]=df["price_gbp"].str.replace(r"[^\d.]","",regex=True) # Garde uniquement les caractéres numerique et le " . "
    df["price_gbp"]=df["price_gbp"].astype(float)                  # Change le type en float
    print(f"nombre de livres :{len(livres)}")                      # Verification
    return df

# === TRANSFORMATION 1 : jointure des tables

#-- Jointure 1 : sales et books
def transform_sales(sales, books, countries, channels, rate):
    nb_ventes=len(sales)                                    # on garde le nombre de ventes AVANT la jointure
    df= pd.merge(sales, books, on="book_name", how="inner") # join le df books (titres + ventes) aux ventes, avec book_name en clé
    if len(df) != nb_ventes:                        # Contrôle : aucune vente perdue (ni dupliquée)
        raise RuntimeError(
            f"Jointure ventes/livres : {len(df)} lignes au lieu de {nb_ventes}"
        )
    print(f"Jointure ventes + livres : {len(df)} lignes")      # Contrôle visuel

        # --- Jointure 2 : ventes + pays ---
    # Anomalie : NL absent de la table countries → ligne ajoutée (source non modifiée)
    nl = pd.DataFrame([{"country_code": "NL", "country_name": "Netherlands",   # Une ligne, mêmes colonnes que countries
                        "currency_code": "EUR", "vat_rate": 21.0,
                        "region": "Europe"}])                                  # Supression de la colonne is_active pour countries
    countries = pd.concat([countries, nl], ignore_index=True)                  # Empile NL sous countries (11 lignes)

    df = pd.merge(df, countries, on="country_code", how="left")                # Ajoute les infos pays, garde toutes les ventes

    if len(df) != nb_ventes:                                                   # Contrôle : aucune vente dupliquée
        raise RuntimeError(f"Jointure ventes/pays : {len(df)} lignes au lieu de {nb_ventes}")
    if df[["country_name", "region"]].isna().any().any():                      # Contrôle : un nom ou une région vide 
        inconnus = df.loc[df["country_name"].isna(), "country_code"].unique()  # Codes pays sans correspondance
        raise RuntimeError(f"Pays absents de la table de référence : {inconnus}")
    print(f"Jointure ventes + pays : {len(df)} lignes")                        # Contrôle visuel (240 attendu)

    # --- Jointure 3 : ventes + canaux actifs (requête 1 de queries.sql) ---
    df = pd.merge(df, channels, on="channel_code", how="left")         # Ajoute le nom et le coût du canal

    if len(df) != nb_ventes:                                           # Contrôle : aucune vente dupliquée
        raise RuntimeError(f"Jointure ventes/canaux : {len(df)} lignes au lieu de {nb_ventes}")
    if df["channel_name"].isna().any():                                # Contrôle : vente sur un canal inactif ou inconnu ?
        inconnus = df.loc[df["channel_name"].isna(), "channel_code"].unique()
        raise RuntimeError(f"Ventes sur des canaux inactifs ou inconnus : {inconnus}")
    print(f"Jointure ventes + canaux : {len(df)} lignes")              # Contrôle visuel (240 attendu)

   
    # --- TRANSFORMATION 2 : le ventes doivent être anonymes

    df=df.drop(columns=["customer_first_name","customer_last_name"])        # Suppression des noms et prénoms des clients

     # --- TRANSFORMATION 3 : Convertir en format date

    df["order_date"]=pd.to_datetime(df["order_date"])                   # order_date en format date
    print(f"Dates : type {df['order_date'].dtype}")                     # Vérification de la conversion



     # --- TRANSFORMATION 4 : Création du CA en £ et en €

    df["revenue_gbp"] = df["price_gbp"] * df["quantity"] * (1 - df["discount_rate"]) # Nouvelle colonne CA , prix * quantité - remise
    df["revenue_eur"] = df["revenue_gbp"] * rate                                      # Nouvelle colonne CA en euro , multiplie le ca gbp par le taux
    print(f"Table transformée : {df.shape[0]} lignes, {df.shape[1]} colonnes")
    print(df.columns.tolist())                                                           # Liste des colonnes finales

# --- Création de dim_books

    dim_books = df[["book_id","book_name","price_gbp"]]                                  # dimension book : on récupere le book_id
    dim_books = dim_books.drop_duplicates()                                              # suppression des doublons car un même livre apparaitra pour chaque ventes

# --- Création de dim_countries

    dim_countries = countries                                                           # dimension pays : référentiel complet (11 pays, NL inclus)


# --- Création de fact_sales

    fact_sales = df[["order_id","order_date","book_id","country_code","channel_code","quantity","discount_rate","revenue_gbp","revenue_eur"]] # faits ventes, on garde uniquement les colonnes necessaires
    
    return df , dim_books , dim_countries , fact_sales                                                         



 # === TRANSFORMATION : agrégation par pays ===
def aggregate_by_country(df_final):
    result = df_final.groupby(["country_code", "country_name"], as_index=False).agg(
        total_orders=("order_id", "nunique"),          # nb de commandes distinctes
        total_quantity=("quantity","sum"),             # somme des quantités
        total_revenue_gbp=("revenue_gbp","sum"),       # somme des revenue en £
        total_revenue_eur=("revenue_eur","sum"),)      # somme des revenue en €
    result[["total_revenue_gbp", "total_revenue_eur"]] = result[["total_revenue_gbp", "total_revenue_eur"]].round(2)  # Arrondi à deux chiffres aprés la virgule
    result=result.sort_values("total_revenue_eur", ascending=False)                                                   # Range par CA dé croissant
    return result

 # === CHARGEMENT  ===

def load(sales_by_country,channels,dim_books,dim_countries,fact_sales):
 
    con = sqlite3.connect("bookworld_final.db")
    sales_by_country.to_sql("sales_by_country", con , if_exists="replace", index= False)
    channels.to_sql("dim_channels", con , if_exists= "replace", index= False)
    dim_books.to_sql("dim_books", con , if_exists="replace", index=False)
    dim_countries.to_sql("dim_countries",con , if_exists="replace", index= False)
    fact_sales.to_sql("fact_sales",con , if_exists="replace", index= False)
    con.close()




# === POINT D'ENTRÉE : s'exécute uniquement avec "python pipeline.py" ===
if __name__ == "__main__":
    sales = extract_sales("sales_raw.csv")                            # Étape 1 : charge les ventes
    countries = extract_countries("bookworld_reference.db")           # Étape 2 : charge les pays
    channels = extract_channels("bookworld_reference.db")             # Étape 2 bis : charge les canaux de ventes
    rate = extract_rate()                                             # Étape 3 : récupère le taux de change
    books = extract_price()                                           # Etape 4 : récupère les prix
    df_final, dim_books, dim_countries, fact_sales = transform_sales(sales, books, countries, channels, rate)     # Étape 5 : transformation
    sales_by_country = aggregate_by_country(df_final)                 # Étape 6  : agrégation par pays
    print(sales_by_country)
    load(sales_by_country, channels, dim_books, dim_countries, fact_sales)  # Etapes 7 : Chargement des tables