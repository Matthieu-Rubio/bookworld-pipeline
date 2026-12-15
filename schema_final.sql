
-- Base finale BookWorld 
-- Modèle en étoile : 1 table de faits (fact_sales),
-- 3 dimensions (dim_countries , dim_channels , dim_books), et la table agrégée sales_by_country 


-- Dimension pays : référentiel complet (11 pays, NL inclus)
CREATE TABLE "dim_countries" (
  "country_code"  TEXT PRIMARY KEY,
  "country_name"  TEXT,
  "currency_code" TEXT,
  "vat_rate"      REAL,
  "region"        TEXT
);

-- Dimension livres : une ligne par livre 
CREATE TABLE "dim_books" (
  "book_id"   TEXT PRIMARY KEY,
  "book_name" TEXT,
  "price_gbp" REAL
);

-- Dimension canaux : canaux de vente actifs
CREATE TABLE "dim_channels" (
  "channel_code"         TEXT PRIMARY KEY,
  "channel_name"         TEXT,
  "acquisition_cost_gbp" REAL
);

-- Table de faits : une ligne par vente, pas de clé primaire sur order_id : une commande pourrait contenir plusieurs lignes
CREATE TABLE "fact_sales" (
  "order_id"      TEXT,
  "order_date"    TIMESTAMP,
  "book_id"       TEXT REFERENCES "dim_books"("book_id"),
  "country_code"  TEXT REFERENCES "dim_countries"("country_code"),
  "channel_code"  TEXT REFERENCES "dim_channels"("channel_code"),
  "quantity"      INTEGER,
  "discount_rate" REAL,
  "revenue_gbp"   REAL,
  "revenue_eur"   REAL
);

-- Table agrégée : CA par pays 
CREATE TABLE "sales_by_country" (
  "country_code"      TEXT PRIMARY KEY REFERENCES "dim_countries"("country_code"),
  "country_name"      TEXT,
  "total_orders"      INTEGER,
  "total_quantity"    INTEGER,
  "total_revenue_gbp" REAL,
  "total_revenue_eur" REAL
);