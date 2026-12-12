"""Project paths and shared configuration defaults.

Pricing and exchange-rate values stay empty until verified by the author.
Runtime LLM model target: openai/gpt-oss-20b.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# daily-brew/ (repository root)
ROOT_DIR = Path(__file__).resolve().parents[2]
KB_PATH = ROOT_DIR / "kb" / "knowledge_base.json"
EVAL_DIR = ROOT_DIR / "eval"
QUESTIONS_PATH = EVAL_DIR / "questions.txt"
DEV_QUESTIONS_PATH = EVAL_DIR / "dev_questions.txt"
EXPECTED_PATH = EVAL_DIR / "expected.md"
MANUAL_SCORES_PATH = EVAL_DIR / "manual_scores.csv"
RESULTS_BASELINE_PATH = ROOT_DIR / "results_baseline.json"
RESULTS_IMPROVED_PATH = ROOT_DIR / "results_improved.json"

load_dotenv(ROOT_DIR / ".env")

# Generation settings — identical for baseline and optimized.
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_TEMPERATURE = float(os.getenv("GROQ_TEMPERATURE", "0.2"))
GROQ_REASONING_EFFORT = os.getenv("GROQ_REASONING_EFFORT", "low")
GROQ_MAX_COMPLETION_TOKENS = int(os.getenv("GROQ_MAX_COMPLETION_TOKENS", "1024"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Leave empty until verified; metrics must show cost as pending when missing.
PRICE_INPUT_USD_PER_M = os.getenv("PRICE_INPUT_USD_PER_M", "")
PRICE_OUTPUT_USD_PER_M = os.getenv("PRICE_OUTPUT_USD_PER_M", "")
USD_TO_INR = os.getenv("USD_TO_INR", "")
PRICING_DATE = os.getenv("PRICING_DATE", "")

# Benchmark pacing (excluded from measured per-question latency).
BENCHMARK_PAUSE_S = float(os.getenv("BENCHMARK_PAUSE_S", "2.0"))
