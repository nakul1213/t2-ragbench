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
    - name: id
      type: string
    - name: context_id
      type: string
    - name: split
      type: string
    - name: question
      type: string
    - name: program_answer
      type: string
    - name: original_answer
      type: string
    - name: context
      type: string
    - name: table
      type: string
    - name: pre_text
      type: string
    - name: post_text
      type: string
    - name: file_name
      type: string  # <- link to the PDF file
    - name: company_name
      type: string
    - name: company_symbol
      type: string
    - name: report_year
      type: int32
    - name: page_number
      type: int32
    - name: company_sector
      type: string
    - name: company_industry
      type: string
    - name: company_headquarters
      type: string
    - name: company_date_added
      type: string
    - name: company_cik
      type: int32
    - name: company_founded
      type: string
  task_categories:
    - question-answering
    - table-question-answering
---