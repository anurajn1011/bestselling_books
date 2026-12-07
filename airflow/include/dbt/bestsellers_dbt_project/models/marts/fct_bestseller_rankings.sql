-- models/marts/fct_bestseller_rankings.sql
{{ config(materialized='table') }}

SELECT
    row_id,
    book_key,
    {{ dbt_utils.generate_surrogate_key(['country_of_origin']) }} AS country_of_origin_key,
    rank_date,
    book_rank
FROM {{ ref('stg_bestsellers') }}