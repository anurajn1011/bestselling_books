-- models/intermediate/int_book_author.sql
{{ config(materialized='view') }}

WITH base AS (
    SELECT
        book_key,
        authors,
        SPLIT(nationalities, ';') AS nat_list,
        SPLIT(REPLACE(author_gender, ',', ';'), ';')    AS gen_list
    FROM {{ ref('stg_bestsellers') }}
    WHERE authors IS NOT NULL
)

SELECT
    b.book_key,
    f.index AS author_position,
    TRIM(f.value::VARCHAR) AS author_name,
    TRIM(IFF(ARRAY_SIZE(b.nat_list) = 1,
             b.nat_list[0], b.nat_list[f.index])::VARCHAR) AS author_nationality,
    CASE UPPER(TRIM(IFF(ARRAY_SIZE(b.gen_list) = 1,
                        b.gen_list[0], b.gen_list[f.index])::VARCHAR))
        WHEN 'M' THEN 'Male'
        WHEN 'W' THEN 'Female'
        WHEN 'N' THEN 'Non-binary'
        ELSE 'Unknown'
    END AS author_gender
FROM base AS b,
     LATERAL FLATTEN(input => SPLIT(b.authors, ';')) AS f
WHERE TRIM(f.value::VARCHAR) <> ''