---
configs:
- config_name: FinQA
  data_files:
    - split: train
      path: "data/FinQA/train.jsonl"
    - split: dev
      path: "data/FinQA/dev.jsonl"
    - split: test
      path: "data/FinQA/test.jsonl"
- config_name: ConvFinQA
  data_files:
    - split: turn_0
      path: "data/ConvFinQA/turn_0.jsonl"
license: cc-by-4.0
task_categories:
  - question-answering
  - table-question-answering
---