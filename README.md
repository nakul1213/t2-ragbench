---
pretty_name: FinQA and ConvFinQA PDF QA
tags:
- pdf
- question-answering
- table-question-answering

configs:
- config_name: FinQA
  data_files:
    - split: train
      path: "data/FinQA/train/metadata.jsonl"
    - split: dev
      path: "data/FinQA/dev/metadata.jsonl"
    - split: test
      path: "data/FinQA/test/metadata.jsonl"
- config_name: ConvFinQA
  data_files:
    - split: all
      path: "data/ConvFinQA/metadata.jsonl"

license: cc-by-4.0

---