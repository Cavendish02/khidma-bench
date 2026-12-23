---
license: cc-by-4.0
language:
- ar
pretty_name: khidma-bench
task_categories:
- text-generation
tags:
- arabic
- arabic-dialects
- agents
- tool-use
- benchmark
- customer-service
size_categories:
- n<1K
configs:
- config_name: retail
  data_files: data/retail.jsonl
- config_name: clinic
  data_files: data/clinic.jsonl
- config_name: telecom
  data_files: data/telecom.jsonl
---

# khidma-bench

A τ-bench-style benchmark for tool-using customer-service agents in **Gulf, Egyptian and MSA Arabic**.
Code, harness and results: https://github.com/Cavendish02/khidma-bench

## Contents

- `data/{retail,clinic,telecom}.jsonl`: 63 tasks (21 goals × 3 dialects). Paired: the same goal appears in each dialect, and only the dialect changes.
- `env/<domain>/`: the starting database (`db.json`) and the policy (`policy.md`) the agent must follow. The tools are in the GitHub repo.

## Task fields

`id`, `domain`, `dialect` (gulf/egy/msa), `goal_id`, `persona`, `user_goal` (hidden goal given to the user simulator), `known_info`, `expected_actions` (gold tool calls; replaying them gives the target DB state), `expected_outputs` (strings the agent must say), `expect_handoff`, `policy_traps`, `author`, `reviewer`, `version`.

## Scoring

A task passes when (1) the final DB hash equals the hash from replaying `expected_actions`, (2) every expected output appears in the agent's messages after Arabic normalisation, and (3) the handoff decision matches. Report pass^k over k trials, plus per-dialect scores.

## Data statement

- All people, phone numbers, orders and businesses are **fictional**. There is no personal data.
- Authored natively in Arabic by one author (Gulf/Egyptian/MSA), not translated. Native-speaker review is still pending (`reviewer: pending`).
- Version 0.2 is small (63 tasks) and is meant to grow to ~150.

## Limitations

The user is an LLM simulator, so its dialect can drift, which the harness measures. The domains are simplified. Results depend on the simulator model.

## License

CC BY 4.0 (data). The code is MIT.
