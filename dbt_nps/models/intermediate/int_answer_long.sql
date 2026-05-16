select
  s.response_id,
  s.question_node_id,
  q.display_name as question_name,
  q.module,
  'score' as answer_kind,
  s.score_value::text as answer_value
from {{ source('core', 'answer_score') }} s
join {{ source('core', 'question_node') }} q on q.id = s.question_node_id

union all

select
  c.response_id,
  c.question_node_id,
  q.display_name as question_name,
  q.module,
  'choice' as answer_kind,
  c.option_value as answer_value
from {{ source('core', 'answer_choice') }} c
join {{ source('core', 'question_node') }} q on q.id = c.question_node_id

union all

select
  t.response_id,
  t.question_node_id,
  q.display_name as question_name,
  q.module,
  'text' as answer_kind,
  t.text_value as answer_value
from {{ source('core', 'answer_text') }} t
join {{ source('core', 'question_node') }} q on q.id = t.question_node_id
