select
  q.module,
  q.display_name as question_name,
  count(*) as n,
  avg(s.score_value) as mean_score,
  avg(case when s.score_value >= 9 then 1 else 0 end) as promoter_rate,
  avg(case when s.score_value <= 6 then 1 else 0 end) as detractor_rate,
  avg(case when s.score_value >= 9 then 1 else 0 end)
    - avg(case when s.score_value <= 6 then 1 else 0 end) as nps_like
from {{ source('core', 'answer_score') }} s
join {{ source('core', 'question_node') }} q on q.id = s.question_node_id
group by 1, 2
