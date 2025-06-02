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
      path: "data/FinQA/train/*"
    - split: dev
      path: "data/FinQA/dev/*"
    - split: test
      path: "data/FinQA/test/*"
- config_name: ConvFinQA
  data_files:
    - split: turn_0
      path: "data/ConvFinQA/*"

license: cc-by-4.0

---