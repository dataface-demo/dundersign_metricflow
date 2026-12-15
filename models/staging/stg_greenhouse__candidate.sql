{{ config(materialized='view') }}

select
    id                                            as candidate_id,
    first_name,
    last_name,
    title,
    nullif(company, '')                           as company,
    private                                       as is_private,
    cast(created_at as timestamp)                 as created_at,
    cast(last_activity_at as timestamp)               as last_activity_at,
    cast(updated_at as timestamp)                  as updated_at,
    cast(_fivetran_synced as timestamp)            as _fivetran_synced
from {{ source('greenhouse', 'candidate') }}
where coalesce(_fivetran_active, true)
