select
  e.id as edge_id,
  source_q.display_name as source_question,
  target_q.display_name as target_question,
  e.edge_type,
  e.condition_json,
  e.confidence
from {{ source('core', 'question_edge') }} e
join {{ source('core', 'question_node') }} source_q on source_q.id = e.source_question_id
join {{ source('core', 'question_node') }} target_q on target_q.id = e.target_question_id
