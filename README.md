---
configs:
- config_name: FinQA
  data_files:
    - split: train
      path: "FinQA/train.jsonl"
    - split: dev
      path: "FinQA/dev.jsonl"
    - split: test
      path: "FinQA/test.jsonl"
- config_name: ConvFinQA
  data_files:
    - split: all
      path: "ConvFinQA/all.jsonl"
license: cc-by-4.0
task_categories:
  - question-answering
  - table-question-answering
---