-- models/marts/bridge_author_nationalities.sql
{{ config(materialized='table') }}

SELECT DISTINCT
    {{ dbt_utils.generate_surrogate_key(['a.author_name']) }} AS author_key,
    TRIM(n.value::VARCHAR) AS nationality
FROM {{ ref('int_book_authors') }} AS a,
     LATERAL FLATTEN(input => SPLIT(a.author_nationality, ',')) AS n
WHERE TRIM(n.value::VARCHAR) <> ''