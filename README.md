# Product Compare Assistant

> A RAG-based assistant that helps online shoppers compare similar headphones by retrieving evidence from product descriptions, customer reviews, and technical reference documents and generating explainable, source-cited comparisons.

## Problem Statement
The growth of e-commerce has given consumers many alternatives, but product specifications, descriptions, and reviews are spread across separate pages and formats, so shoppers must manually collect and synthesise information to find meaningful differences between similar products such as headphones. Search and filtering tools narrow the choices but cannot answer natural-language comparison questions with contextual explanations. This project applies AI engineering, specifically retrieval-augmented generation with citation and refusal guardrails, to retrieve evidence from product documents, generate explainable comparisons, and ground every answer in retrieved sources to improve transparency and reliability.

## Evidence of the Problem
- Online shoppers rely heavily on product information when making decisions. Amsl, S., Watson, I., Teller, C., & Wood, S. (2023). Presenting products on websites – the importance of information quality criteria for online shoppers. *International Journal of Retail & Distribution Management, 51*(9/10). https://doi.org/10.1108/ijrdm-04-2023-0266
- Explaining the differences between similar products is a recognised challenge in online shopping that motivates research on automatically generated comparisons. Vedula, N., Collins, M. D., Agichtein, E., & Rokhlenko, O. (2023). Generating explainable product comparisons for online shopping. https://doi.org/10.1145/3539597.3570489

## Initial Related Work / Existing Approaches
- **RTINGS headphone reviews and Compare tool.** RTINGS.com. (n.d.). How we test headphones. https://www.rtings.com/headphones/learn/how-we-test. Key limitation: comparisons cover only the products RTINGS chooses to buy and test, and rely on lab measurements, scores, and graphs that shoppers must interpret themselves. No natural-language needs-based Q&A found.
- **Versus.com product comparison platform.** Versus. (n.d.). Versus: Compare products. https://versus.com (Retrieved October 21, 2026). Key limitation: structured, specification-based comparison across many product categories, not designed to answer natural-language needs-based questions with cited review evidence.
- **Explainable product comparison generation.** Vedula, N., Collins, M. D., Agichtein, E., & Rokhlenko, O. (2023). Generating explainable product comparisons for online shopping. https://doi.org/10.1145/3539597.3570489. Key limitation: non-personalized to a shopper's specific needs; Users cannot ask goal-oriented questions because the comparisons are primarily attribute-driven.
- **Alexa for Shopping (Amazon).** Amazon Staff. (2026, May 13). Alexa for Shopping: Amazon's AI assistant for personalized shopping. *About Amazon*. https://www.aboutamazon.com/news/retail/alexa-for-shopping-ai-assistant. Key limitation: proprietary and closed; the system cannot be independently reproduced or objectively evaluated by researchers.
- **Product question answering survey.** Deng, Y., Zhang, W., Yu, Q., & Lam, W. (2023). Product question answering in e-commerce: A survey. *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, 11951–11964. https://doi.org/10.18653/v1/2023.acl-long.667. Key limitation: existing product QA methods struggle with answer reliability and trustworthiness, and generation-based methods suffer from hallucination.

## Project Objectives
- O1: To design a document-grounded AI product comparison assistant for headphones, based on public product metadata, customer reviews, and supporting technical reference documents.
- O2: To develop the assistant with hybrid retrieval, citation of source products, documents, and guardrails.
- O3: To evaluate the assistant on retrieval quality, answer faithfulness and citation accuracy, refusal correctness, and latency.

## Target Users
Online shoppers comparing similar headphones, particularly those who are not technical experts and want plain-language differences backed by evidence.

## Data Sources
- Source 1 (S01): Amazon Reviews 2023, item metadata for the headphones category (Electronics, "Headphones & Earbuds"). Hou et al. (2024), McAuley Lab, UC San Diego. URL: [https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023)
- Source 2 (S02): Amazon Reviews 2023, customer reviews of the same products (first 500,000 review rows scanned). URL: [https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023)
- Source 3 (S03): Lee, E. M., Subramaniam, C., & Park, S. (2025). Perceived risk and fashion on the intention to adopt wireless earbuds in the United States using a partial least squares-structural equation modeling approach: Empirical study. _JMIR Formative Research, 9_, e56887. CC BY 4.0. URL: [https://doi.org/10.2196/56887](https://doi.org/10.2196/56887)
- Source 4 (S04): Gutierrez-Parera, P., & Lopez, J. J. (2016). Influence of the quality of consumer headphones in the perception of spatial audio. _Applied Sciences, 6_(4), 117. CC BY. URL: [https://doi.org/10.3390/app6040117](https://doi.org/10.3390/app6040117)
- Source 5 (S05): Välimäki, V., & Reiss, J. D. (2016). All about audio equalization: Solutions and frontiers. _Applied Sciences, 6_(5), 129. CC BY. URL: [https://doi.org/10.3390/app6050129](https://doi.org/10.3390/app6050129)

## Current Project State (16 December 2026)

The Week 4 follow-up checks and cleaning/indexing work are recorded as complete for private coursework use, but residual review-text findings remain: 107 excess repeated-text occurrences, 19 phone-like patterns, and 10 HTML-tag matches need reconciliation; review text has not been checked for personal names. S01/S02 have no stated licence and must remain private. S04/S05 are confirmed CC BY 4.0, and prepared S01/S02 samples have been removed from the public repository. The audited reference index has 95 chunks, and the separate FR7 knowledge-base index has 77 records; its claims and source-page rights remain under review.

The Topic 5 model-selection mini evaluation has now run on 10 synthetic practice items using two local models. Both completed all 10 items without execution errors: Qwen2.5-1.5B-Instruct scored 0/10, and Phi-3.5-mini-instruct scored 8/10 (exactly the threshold; 7/10 if the fabricated content in E07 is counted as a failure). The MSDR records a **provisional** Phi selection for practice integration only. This small synthetic test is not a real-data, retrieval, end-to-end, or production-readiness evaluation. ES1/ES2/ES4 remain unverified candidate sets; ES3/ES5 and system-level evaluation are outstanding. The `src/` and `prompts/` folders still do not contain the assistant implementation.

## Weekly Progress
| Week | Focus | Deliverables and current status |
| --- | --- | --- |
| W1 | System map and project scope | [Project scope](docs/week1_project_scope.md), [system map](docs/week1_system_map.png), and observation sheet. Complete. |
| W2 | Requirements, evaluation criteria, and V1 architecture | [Requirements](docs/week2_requirements.md), [evaluation criteria](docs/week2_evaluation_criteria.md), and [architecture decisions](docs/week2_architecture_decisions.md). Complete. |
| W3 | Data inventory, preparation, and V1 pipeline | [Pipeline notebook](notebooks/week3_pipeline.ipynb), [data inventory](docs/week3_data_inventory.md), [pipeline decisions](docs/week3_pipeline_decisions.md), [manifest](data/week3_manifest.json), and [pipeline outputs](data/pipeline_v1/). Historical Week 3 counts are unchanged. |
| W4 | Data quality, bias, and responsible-data audit | [Audit report](docs/week4_data_quality_report.md) and [audit checks](docs/week4_audit_checks.py). C1/C2 follow-up is recorded as complete; S04/S05 licences are confirmed and S01/S02 samples were removed. Residual review-text and N.V. items remain. Conditional GO for private coursework only. |
| W5 | FR7 technical knowledge base | [Grounded draft](Headphone%20Technical%20Knowledge%20Base%20v1%20(Grounded%20Draft).md): 80 drafted entries; [separate index](data/processed/kb_v1_index.jsonl): 77 records after excluding three hearing-health entries. Source and claim review remains open; this is not the Week 3 pipeline run. |
| W6 | Evaluation-set preparation | [ES1](evaluation/es1_candidates.csv): 60 unverified cases; [ES2](evaluation/es2_queries_filled.csv): 36 unverified guardrail/control cases; [ES4](evaluation/es4_candidates.csv): 572 mixed-review candidates to screen. ES3/ES5 and system evaluation remain outstanding. |

## Topic 5 Lab — Model Selection (16 December 2026)

- **Evaluation specification:** [week5_private_eval.json](evaluation/week5_private_eval.json), version 1.0; 10 synthetic items with predefined ground truth and scoring notes. It contains no S01/S02 content.
- **Runner and notebook:** [week5_run_eval.py](evaluation/week5_run_eval.py) and [week5_model_selection.ipynb](notebooks/week5_model_selection.ipynb).
- **Run evidence:** [manually scored evaluation results](evaluation/week5_evaluation_results.csv) and [evaluation summary](evaluation/week5_summary.md). The single results CSV contains all 20 model/item rows with `manual_score` and `manual_note` populated. On a Colab Tesla T4, each candidate completed 10/10 calls with zero execution errors. Generation-only median times (excluding load and warm-up) were 3.91 s for Qwen2.5-1.5B-Instruct and 4.82 s for Phi-3.5-mini-instruct.
- **Decision:** [Model Selection Decision Record](docs/week5_model_selection_decision_record.md) provisionally selects local Phi-3.5-mini-instruct for practice integration only. It passed the mini-evaluation threshold at exactly 8/10, but its result falls to 7/10 if E07’s fabricated content is counted as a failure; it also failed both scope/refusal probes. It is not approved for user-facing release.
- **Before commit/submission:** The duplicate results CSV has been removed; keep `evaluation/week5_evaluation_results.csv` as the single manually scored results file. Confirm the MSDR scoring note and owner/reviewer metadata, and export the required PDF.
