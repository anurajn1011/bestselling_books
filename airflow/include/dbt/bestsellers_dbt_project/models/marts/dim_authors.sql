-- models/marts/dim_authors.sql
{{ config(materialized='table') }}

SELECT
    {{ dbt_utils.generate_surrogate_key(['author_name']) }} AS author_key,
    author_name,
    MAX(author_gender) AS author_gender
FROM {{ ref('int_book_authors') }}
GROUP BY author_name