select
  id as question_node_id,
  survey_version_id,
  source_column,
  display_name,
  module,
  question_type,
  is_score,
  is_open_text,
  ordinal,
  confidence
from {{ source('core', 'question_node') }}
