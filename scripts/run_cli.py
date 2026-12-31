"""Run the whole pipeline from the terminal on the bikeshop case (no API / UI needed).
Usage: python -m scripts.run_cli [--mode eco]"""
import argparse
import json

import config
from pipeline import orchestrator
from utils.pdf_utils import extract_text

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default=None)
args = ap.parse_args()

text = extract_text(next(config.BUSINESS_DIR.glob("*.pdf")))
res = orchestrator.run(text, args.mode, progress=print)
print(json.dumps(res["usage"], indent=2))
print("Score:", res["evaluation"]["score"], "| log:", config.LOG_DIR / f"run_{res['run_id']}.json")
