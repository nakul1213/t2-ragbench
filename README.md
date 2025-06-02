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
      path: "FinQA/train/metadata.jsonl"
    - split: dev
      path: "FinQA/dev/metadata.jsonl"
    - split: test
      path: "FinQA/test/metadata.jsonl"
- config_name: ConvFinQA
  data_files:
    - split: all
      path: "ConvFinQA/metadata.jsonl"

license: cc-by-4.0

dataset_info:
  features:
    id: string
    context_id: string
    split: string
    question: string
    program_answer: string
    original_answer: string
    context: string
    table: string
    pre_text: string
    post_text: string
    file_name: string
    company_name: string
    company_symbol: string
    report_year: int32
    page_number: int32
    company_sector: string
    company_industry: string
    company_headquarters: string
    company_date_added: string
    company_cik: int32
    company_founded: string
  task_categories:
    - question-answering
    - table-question-answering
---