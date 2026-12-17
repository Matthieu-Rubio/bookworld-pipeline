------ REQUETES ------

-- Requête 1 (filtre) : canaux de vente actifs, avec leur coût d'acquisition
-- Selectionne les colonnes de la table channels sauf "is_active", dans lesquels is_active=1

SELECT channel_code , channel_name , acquisition_cost_gbp      -- sélectionne les colonnes channel_code, channel_name et acquisition_cost_gbp
FROM channels                                                  -- selectionne dans la table channels 
WHERE is_active=1 ;                                             -- filtre pour ne garder que les canaux actifs (is_active=1)

-- Requête 2 (enrichissement) : informations des pays, sans filtre
-- Sélectionne les colonne de countries sans "is_active" et sans filtres. Car le portugal apparait inactif alors qu'il a pourtant des ventes    

SELECT country_code , country_name, currency_code, vat_rate, region
FROM COUNTRIES ;

-- Requête 3 (contrôle qualité) : vérifie qu'aucun code pays n'est en double
-- Un doublon dupliquerait des ventes lors de la jointure
SELECT country_code, COUNT(*) AS nb           -- compte le nombre d'occurrences de chaque code pays
FROM countries                                -- selectionne dans la table countries
GROUP BY country_code                         -- group by le code pays pour compter les occurrences
HAVING COUNT(*) > 1;                          -- filtre pour ne garder que les codes pays ayant plus d'une occurrence (donc les doublons)