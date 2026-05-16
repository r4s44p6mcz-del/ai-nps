select
  evidence_type,
  support_status,
  count(*) as evidence_count
from {{ source('analytics', 'evidence_item') }}
group by 1, 2
