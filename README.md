---
dataset_info:
  features:
  - name: id
    dtype: string
  - name: question
    dtype: string
  - name: program_answer
    dtype: string
  - name: context
    dtype: string
  - name: company_name
    dtype: string
  - name: company_sector
    dtype: string
  - name: report_year
    dtype: int64
  - name: __index_level_0__
    dtype: int64
  splits:
  - name: finqa
    num_bytes: 39800785
    num_examples: 8281
  download_size: 12907081
  dataset_size: 39800785
configs:
- config_name: default
  data_files:
  - split: finqa
    path: data/finqa-*
---
