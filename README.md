---
pretty_name: T2-RAGBench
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
- config_name: VQAonBD
  data_files:
    - split: validation_5
      path: "data/VQAonBD/*"
- config_name: TAT-DQA
  data_files:
    - split: train
      path: "data/TAT-DQA/train/*"
    - split: dev
      path: "data/TAT-DQA/dev/*"
    - split: test
      path: "data/TAT-DQA/test/*"

license: cc-by-4.0

---