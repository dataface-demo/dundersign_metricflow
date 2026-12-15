{{ config(materialized='view') }}

select
    id                                            as application_id,
    candidate_id,
    stage_id                                      as current_stage_id,
    source_id,
    recruiter_id,
    coordinator_id,
    status,
    prospect                                      as is_prospect,
    nullif(location_address, '')                  as location_address,
    cast(created_at as timestamp)                  as applied_at,
    cast(last_activity_at as timestamp)            as last_activity_at,
    cast(rejected_at as timestamp)                 as rejected_at,
    cast(_fivetran_synced as timestamp)            as _fivetran_synced
from {{ source('greenhouse', 'application') }}
where coalesce(_fivetran_active, true)
