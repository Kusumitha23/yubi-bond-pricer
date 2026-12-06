import argparse
import json
import sys
from decimal import DecimalException
from pathlib import Path
from .engine import price, elasticity


def evaluate(record):
    result = price(record["term"], record["market"], details=True)
    if "demand" in record:
        result["demand_elasticity"] = elasticity(record["demand"])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", default="sample.jsonl", help="JSONL file or - for stdin")
    args = parser.parse_args()
    stream = sys.stdin if args.input == "-" else Path(args.input).open(encoding="utf-8")
    failed = False
    try:
        for line_no,line in enumerate(stream,1):
            try:
                result = evaluate(json.loads(line))
            except (ValueError, KeyError, TypeError, OverflowError, DecimalException) as exc:
                result = {"error":str(exc)}
                failed = True
            print(json.dumps({"line":line_no, **result}))
    finally:
        if stream is not sys.stdin:
            stream.close()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
