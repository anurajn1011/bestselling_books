-- models/marts/dim_books.sql
{{ config(materialized='table') }}

SELECT
    book_key,
    book_title,
    publisher,
    MAX(country_of_publication) AS country_of_publication
FROM {{ ref('stg_bestsellers') }}
GROUP BY book_key, book_title, publisher