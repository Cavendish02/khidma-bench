# khidma-bench

[![ci](https://github.com/Cavendish02/khidma-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/Cavendish02/khidma-bench/actions/workflows/ci.yml) [![release](https://img.shields.io/github/v/release/Cavendish02/khidma-bench)](https://github.com/Cavendish02/khidma-bench/releases) [![HF dataset](https://img.shields.io/badge/%F0%9F%A4%97-dataset-yellow)](https://huggingface.co/datasets/Kyuubi02/khidma-bench) [![code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE) [![data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-green)](DATA_LICENSE.md)

**Can an LLM agent finish a real customer-service task when the customer writes in Gulf or Egyptian Arabic, not textbook MSA?**

khidma-bench (خدمة = service) is an open benchmark in the τ-bench style:
- a simulated customer, with a persona, a dialect and a hidden goal, talks to the agent under test;
- the agent works through tools on a database, under a written policy;
- a run passes only if three things hold:
  - the **final database state** equals the gold state;
  - the agent **told the customer** the required facts;
  - it handed off to a human **exactly when it should**.

> Status: **v0.1, work in progress.** There is one domain (retail) with 7 goals × 3 dialects = 21 tasks. Clinic and telecom are next. See [PLAN.md](PLAN.md).

## Why

Arabic τ-style evaluation already exists in [BabelArena](https://github.com/QwenLM/BabelArena) and [LILT AURORA](https://aurora.lilt.com/), but both translate English tasks into MSA. Arabic function-calling benchmarks ([arXiv 2601.05101](https://arxiv.org/abs/2601.05101), [arabic-agent-eval](https://github.com/Moshe-ship/arabic-agent-eval)) are single-turn. What none of them measures:

- **Dialect.** The same task is paired across Gulf, Egyptian and MSA customers, so the dialect gap is measured with everything else held fixed.
- **Local reality.** The tasks involve cash on delivery, refunds to an IBAN, Arabic-Indic digits and Saudi addresses.
- **Policy violations and handoff correctness**, reported separately from pass/fail.

## Results

See [eval/results.md](eval/results.md). Every number there is generated from raw run logs by `scripts/make_results.py`.

## Reproduce

```
pip install -r requirements.txt
cp .env.example .env            # add a free Groq key; or point LLM_BASE_URL at any OpenAI-compatible / Ollama endpoint
python -m pytest -q             # tool tests + gold-trajectory replay, no key needed
python -m khidma.run --domain retail --model openai/gpt-oss-20b --trials 4
python scripts/make_results.py
bash scripts/ci_local.sh        # same checks as CI: tests, clean regeneration, eval gate, gitleaks
```

## What didn't work (so far)

- **The simulator ended dialogues early.** The first run's simulator often agreed and wrote the stop token in the same message (for example "تمام ###STOP###"), so the agent never heard the consent and the task failed. That is a harness bug, not an agent failure. The harness now delivers the text and gives the agent one last turn.
- **Per-turn dialect detection was too noisy.** Short turns such as a phone number or "ok" carry no dialect signal. Drift is therefore labelled once per dialogue, over all of the simulator's text.

## Licence

Code: MIT. Tasks, seed data and policies: CC BY 4.0 ([DATA_LICENSE.md](DATA_LICENSE.md)). All people, stores and numbers are fictional.
