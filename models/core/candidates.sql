-- Recruiting: one row per Greenhouse candidate. The recruiter and coordinator
-- live on the application (see applications.sql), not here.
select
    c.candidate_id                                as id,
    c.first_name,
    c.last_name,
    c.title,
    c.company,
    c.is_private,
    c.created_at,
    c.last_activity_at,
    c.updated_at
from {{ ref('stg_greenhouse__candidate') }} c
