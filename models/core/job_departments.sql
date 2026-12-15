-- Recruiting: link between jobs and departments, one row per job. The raw
-- feed has no bridge table -- job.department_id carries the link -- so the PK
-- is minted from the (department_id, job_id) pair.
select
    j.department_id || '_' || j.job_id             as id,
    d.department_id,
    j.job_id
from {{ ref('stg_greenhouse__job') }} j
inner join {{ ref('stg_greenhouse__department') }} d on d.department_id = j.department_id
