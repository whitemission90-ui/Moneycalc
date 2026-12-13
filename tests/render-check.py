#!/usr/bin/env python3
"""rent-convert.html 화면 렌더링 스모크 테스트.

브라우저 대신 최소 DOM 스텁을 QuickJS에 올려 실제 render()가 만드는 HTML을 확인합니다.
계산 코어 단위 테스트(tests/run-tests.py)와 함께 돌립니다.

사용: python3 tests/render-check.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "rent-convert.html"

INPUT_DEFAULTS = {
    "jeonse": "30000",
    "dep": "3000",
    "monthly": "70",
    "baseRate": "3.25",
    "delta": "5000",
    "loanRatio": "80",
    "loanRate": "4.0",
    "depositRate": "0",
}
OUTPUTS = ["capBig", "capSub", "capRows", "diag", "adjCaption",
           "adjRows", "adjNote", "loanRows", "loanNote", "totalRows", "totalNote"]

STUB = r"""
var __elements = {};
var document = {
  getElementById: function (id) {
    if (!__elements[id]) __elements[id] = {
      id: id, value: "", innerHTML: "", textContent: "",
      listeners: { input: [], change: [] },
      addEventListener: function (t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); }
    };
    return __elements[id];
  },
  querySelectorAll: function () { return []; }
};
var window = globalThis;
function setInput(id, v) {
  var el = document.getElementById(id);
  el.value = String(v);
  var ls = (el.listeners && el.listeners.input) || [];
  for (var i = 0; i < ls.length; i++) ls[i]();
}
"""


def scripts(html: str):
    core = re.search(r'<script id="rent-core">(.*?)</script>', html, re.S)
    ui = re.search(r'<script id="ui">(.*?)</script>', html, re.S)
    if not core or not ui:
        raise SystemExit("rent-convert.html 에서 계산 스크립트를 찾지 못했습니다")
    return core.group(1), ui.group(1)


def main() -> int:
    try:
        import quickjs  # type: ignore
    except ImportError:
        raise SystemExit("quickjs 모듈이 필요합니다: pip install quickjs")

    core_js, ui_js = scripts(HTML.read_text(encoding="utf-8"))
    ctx = quickjs.Context()
    ctx.eval(STUB)
    ctx.eval(core_js)

    for k, v in INPUT_DEFAULTS.items():
        ctx.eval(f'setInput({json.dumps(k)}, {json.dumps(v)});')
    ctx.eval(ui_js)      # ui 스크립트가 기본값으로 render()를 한 번 실행합니다

    def get(expr):
        return ctx.eval(expr)

    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    # ---- A. 기본 상태 (+5,000만) ----
    adj = get('document.getElementById("adjRows").innerHTML')
    note = get('document.getElementById("adjNote").innerHTML')
    caption = get('document.getElementById("adjCaption").textContent')
    check("기본 상태: 캡션에 증액 기준 표시", "5,000만원 증액" in caption, caption)
    check("기본 상태: 법정 상한 기준 조정 후 월세 481,250원", "481,250원" in adj)
    check("기본 상태: 내 전환율 기준 조정 후 월세 570,370원", "570,370원" in adj)
    check("기본 상태: 두 기준 행이 모두 이름을 밝힘",
          "조정 후 월세 · 법정 상한 기준" in adj and "조정 후 월세 · 내 전환율 기준" in adj)
    check("기본 상태: 기준 없는 '조정 후 월세' 단독 행이 없음", "<span class=\"k\">조정 후 월세</span>" not in adj)
    check("기본 상태: 안내문에 두 기준 병기", "법정 상한(5.25%)" in note and "내 조건 전환율(3.11%)" in note, note[:120])
    check("기본 상태: 음수 부호 없음", ">-" not in adj, adj[:200])

    # ---- B. -5,000 버튼 (음수 방지) ----
    ctx.eval('setInput("delta", "-5000");')
    adj = get('document.getElementById("adjRows").innerHTML')
    note = get('document.getElementById("adjNote").innerHTML')
    check("−5,000: 보증금이 0만원으로 표시", "0만원" in adj)
    check("−5,000: 음수 보증금 없음", "-2,000만원" not in adj and ">-2,000" not in adj)
    check("−5,000: 하한 안내 표시", "0원 미만이 될 수 없습니다" in note)
    check("−5,000: 안내에 실제 적용액(−3,000만원)이 나옴", "3,000만원까지만 반영" in note, note[:200])

    # ---- C. +30,000 입력 (전세보증금 초과) ----
    ctx.eval('setInput("delta", "30000");')
    adj = get('document.getElementById("adjRows").innerHTML')
    note = get('document.getElementById("adjNote").innerHTML')
    check("+30,000: 보증금이 3억(30,000만원)에서 멈춤", ">30,000만원<" in adj, adj)
    check("+30,000: 33,000만원 표시 없음", "33,000만원" not in adj)
    check("+30,000: 상한 안내 표시", "전세보증금을 넘을 수 없습니다" in note)
    check("+30,000: 안내에 실제 적용액(+27,000만원)이 나옴", "27,000만원" in note, note[:240])
    check("+30,000: 월세 0원 구간 안내", "월세가 0원이 되는 구간" in note)
    check("+30,000: 두 기준 모두 0원으로 표기", "두 기준 모두 월세가 0원까지" in note, note[:300])

    # ---- D. 한도 안의 정상값 ----
    ctx.eval('setInput("delta", "1000");')
    adj = get('document.getElementById("adjRows").innerHTML')
    note = get('document.getElementById("adjNote").innerHTML')
    check("+1,000: 보조금 4,000만원", "4,000만원" in adj)
    check("+1,000: 경고문 없음", "넘을 수 없습니다" not in note and "0원 미만" not in note)

    # ---- E. 조정 0 ----
    ctx.eval('setInput("delta", "0");')
    caption = get('document.getElementById("adjCaption").textContent')
    adj = get('document.getElementById("adjRows").innerHTML')
    check("조정 0: 안내 캡션", "입력하면" in caption, caption)
    check("조정 0: 두 기준 월세가 현재 월세", adj.count("700,000원") >= 2, adj)

    # ---- F. 다른 카드들도 정상 렌더 ----
    cap_rows = get('document.getElementById("capRows").innerHTML')
    loan_rows = get('document.getElementById("loanRows").innerHTML')
    total_rows = get('document.getElementById("totalRows").innerHTML')
    check("법정 상한 카드 렌더", "법정 상한 기준 월세" in cap_rows and "1,181,250원" in cap_rows)
    check("전세대출 카드 렌더", "800,000원" in loan_rows and "손익분기 대출금리" in loan_rows)
    check("총비용 카드 렌더", "전세 월 총비용" in total_rows and "월세 월 총비용" in total_rows)

    # ---- G. 극단 입력에서 스크립트 오류 없음 ----
    err = ""
    try:
        for delta in ("-99999", "99999", "0", "-1"):
            ctx.eval(f'setInput("delta", "{delta}");')
            ctx.eval('setInput("dep", "30000");')
            ctx.eval('setInput("dep", "0");')
            ctx.eval('setInput("monthly", "0");')
            ctx.eval('setInput("monthly", "70");')
    except Exception as exc:  # noqa: BLE001
        err = str(exc)
    check("극단 입력에서 오류 없음", err == "", err)

    failed = [c for c in checks if not c[1]]
    for name, ok, detail in checks:
        print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"\n         {detail}"))
    print()
    print(f"{len(checks) - len(failed)} passed, {len(failed)} failed (총 {len(checks)})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
