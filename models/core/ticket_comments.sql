-- Ticket comment thread. Built on Fivetran zendesk staging.
select
    c.ticket_comment_id                         as id,
    c.ticket_id,
    p.id                                         as person_id,
    c.body,
    c.created_at,
    c.is_public,
    c.is_facebook_comment,
    c.is_tweet,
    c.is_voice_comment,
    c._fivetran_synced
from {{ ref('stg_zendesk__ticket_comment') }} c
left join {{ ref('stg_zendesk__user') }} u
    on u.user_id = c.user_id
left join {{ ref('persons') }} p
    on p.product_user_id = u.external_id
