
/*
    Welcome to your first dbt model!
    Did you know that you can also configure models directly within SQL files?
    This will override configurations stated in dbt_project.yml

    Try changing "table" to "view" below
*/

-- {{ config(materialized='table') }}

-- with source_data as (

--     select 1 as id
--     union all
--     select null as id

-- )

-- select *
-- from source_data

/*
    Uncomment the line below to remove records with null `id` values
*/

-- where id is not null

-- models/staging/stg_bestsellers.sql
{{ config(materialized='view') }}

SELECT
    LOWER(TRIM(REPLACE(b.entry_id, '-', '_')))::VARCHAR(200) AS row_id,
    {{ dbt_utils.generate_surrogate_key(['b.title', 'b.publisher']) }} AS book_key,
    TRIM(b.title)::VARCHAR(200) AS book_title,
    TRIM(b.publisher)::VARCHAR(100) AS publisher,
    TRY_TO_TIMESTAMP_NTZ(TO_VARCHAR(b.date))::DATE AS rank_date,
    TRIM(b.country)::VARCHAR(100) AS country_of_origin,
    b.rank::INT AS book_rank,
    b.author::VARCHAR(500) AS authors,
    b.nationality::VARCHAR(500) AS nationalities,
    b.gender::VARCHAR(100) AS author_gender,
    TRIM(b.publication_country)::VARCHAR(200) AS country_of_publication
FROM nu_fivetran_db.nu_fivetran_db.bestseller AS b
WHERE b.title IS NOT NULL