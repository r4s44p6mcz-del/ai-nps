select
  c.id as issue_card_id,
  c.title,
  c.card_json,
  count(e.evidence_item_id) as evidence_count
from {{ source('analytics', 'issue_card') }} c
left join {{ source('analytics', 'issue_card_evidence') }} e on e.issue_card_id = c.id
group by 1, 2, 3
