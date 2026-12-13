#!/usr/bin/env python3
"""rent-convert.html 의 RentCore 계산 코어 테스트 실행기.

HTML 안에 들어 있는 <script id="rent-core"> 본문을 그대로 꺼내 QuickJS로 실행하고,
tests/rent-core.test.js 의 테스트를 돌립니다. (Node가 있으면 `node tests/rent-core.test.js` 대신 사용 가능)

사용: python3 tests/run-tests.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "rent-convert.html"
TESTS = ROOT / "tests" / "rent-core.test.js"


def extract_core(html: str) -> str:
    m = re.search(r'<script id="rent-core">(.*?)</script>', html, re.S)
    if not m:
        raise SystemExit('rent-convert.html 에서 <script id="rent-core"> 를 찾지 못했습니다')
    return m.group(1)


def main() -> int:
    try:
        import quickjs  # type: ignore
    except ImportError:
        raise SystemExit("quickjs 모듈이 필요합니다: pip install quickjs")

    core_js = extract_core(HTML.read_text(encoding="utf-8"))
    test_js = TESTS.read_text(encoding="utf-8")

    ctx = quickjs.Context()
    ctx.eval(core_js)
    ctx.eval(test_js)
    raw = ctx.eval("JSON.stringify(runTests(RentCore))")
    results = json.loads(raw)

    failed = [r for r in results if not r.get("ok")]
    for r in results:
        if r.get("ok"):
            print(f"  ok   {r['name']}")
        else:
            print(f"  FAIL {r['name']}\n         {r.get('detail', '')}")

    print()
    print(f"{len(results) - len(failed)} passed, {len(failed)} failed (총 {len(results)})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
