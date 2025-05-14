---
dataset_info:
  features:
  - name: id
    dtype: string
  - name: question
    dtype: string
  - name: answer
    dtype: string
  - name: context
    dtype: string
  - name: company_name
    dtype: string
  - name: company_sector
    dtype: string
  - name: report_year
    dtype: string
  - name: __index_level_0__
    dtype: int64
  splits:
  - name: finqa
    num_bytes: 39799757
    num_examples: 8281
  - name: convfinqa
    num_bytes: 14610692
    num_examples: 3458
  - name: vaqa
    num_bytes: 14608060
    num_examples: 9820
  - name: tatdqa
    num_bytes: 50294838
    num_examples: 11349
  download_size: 46419070
  dataset_size: 119313347
configs:
- config_name: default
  data_files:
  - split: finqa
    path: data/finqa-*
  - split: convfinqa
    path: data/convfinqa-*
  - split: vaqa
    path: data/vaqa-*
  - split: tatdqa
    path: data/tatdqa-*
---
