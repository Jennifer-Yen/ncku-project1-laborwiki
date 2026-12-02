import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from laborwiki.evaluation import evaluate

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=3)
    p.add_argument("--model", default="qwen3:4b")
    p.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    p.add_argument("--variants", nargs="+", choices=["A", "B", "C"], default=["A", "B", "C"])
    a = p.parse_args()
    evaluate(a.limit, a.variants, a.model, a.backend)
