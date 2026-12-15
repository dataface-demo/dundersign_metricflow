-- Recruiting: one row per candidate application to a job. current_stage_id
-- is a raw greenhouse.job_interview_stage id, carried through unchanged
-- (job_stages.id conforms 1:1 to the raw id -- no join needed, see
-- gl_transactions.accounting_period_id for the same convention).
-- recruiter_id/coordinator_id on the raw table are greenhouse.users ids,
-- resolved to employees.id via the greenhouse_user_id bridge on the
-- employees spine (see employees.sql -- only Toby Flenderson resolves;
-- Holly Flax has no Workday record). That bridge joins on
-- greenhouse.users.primary_email, not on an id -- greenhouse.users.employee_id
-- is unpopulated in this fixture.
select
    a.application_id                               as id,
    a.candidate_id,
    a.current_stage_id,
    a.source_id,
    rec.id                                          as recruiter_employee_id,
    coord.id                                        as coordinator_employee_id,
    a.status,
    a.is_prospect,
    a.location_address,
    a.applied_at,
    a.last_activity_at,
    a.rejected_at
from {{ ref('stg_greenhouse__application') }} a
left join {{ ref('employees') }} rec   on rec.greenhouse_user_id = a.recruiter_id
left join {{ ref('employees') }} coord on coord.greenhouse_user_id = a.coordinator_id
