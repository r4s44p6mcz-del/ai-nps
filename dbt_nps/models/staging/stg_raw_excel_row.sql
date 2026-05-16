select
  id as raw_row_id,
  import_sheet_id,
  row_index,
  row_json
from {{ source('raw', 'excel_row') }}
