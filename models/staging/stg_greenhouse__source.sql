{{ config(materialized='view') }}

select
    id                                            as source_id,
    name,
    type_id                                       as source_type_id,
    type_name                                     as source_type_name,
    cast(_fivetran_synced as timestamp)            as _fivetran_synced
from {{ source('greenhouse', 'source') }}
where coalesce(_fivetran_active, true)
