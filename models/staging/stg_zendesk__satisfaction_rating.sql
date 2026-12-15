{{ config(materialized='view') }}

-- Hand-rolled 1:1 staging model: the Fivetran zendesk package ships no
-- staging model for satisfaction_rating (CSAT arrives via ticket_field_history).
select
    id,
    ticket_id,
    cast(created_at as timestamp)               as created_at,
    score,
    comment,
    reason,
    requester_id,
    assignee_id,
    group_id,
    cast(_fivetran_synced as timestamp)          as _fivetran_synced
from {{ source('zendesk', 'satisfaction_rating') }}
where coalesce(_fivetran_active, true)
