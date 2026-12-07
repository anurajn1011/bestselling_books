-- models/marts/dim_countries.sql
{{ config(materialized='table') }}

SELECT DISTINCT
    {{ dbt_utils.generate_surrogate_key(['country_name']) }} AS country_key,
    country_name
FROM (
    SELECT country_of_origin AS country_name
    FROM {{ ref('stg_bestsellers') }}
    UNION
    SELECT country_of_publication
    FROM {{ ref('stg_bestsellers') }}
)
WHERE country_name IS NOT NULL
  AND country_name <> ''