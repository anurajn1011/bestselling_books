-- models/marts/bridge_book_authors.sql
{{ config(materialized='table') }}

SELECT DISTINCT
    book_key,
    {{ dbt_utils.generate_surrogate_key(['author_name']) }} AS author_key,
    author_position
FROM {{ ref('int_book_authors') }}