#!/usr/bin/env python3
"""hangul-name.html · year-end-tax.html 화면/표기 검사 (브라우저 없이 QuickJS로 실행).

- hangul-name.html: 카드 캔버스의 그리기 명령을 기록해
  · 한옥 크림(Hanok Cream)에서 상단 라벨이 지붕 그래픽 위에 올라가지 않는지
  · 네온(Neon Seoul)에서 하단 도메인 문구가 스카이라인 창문 위에 겹치지 않는지
  · 나머지 두 테마의 상단 라벨 위치는 그대로인지
  를 확인합니다.
- year-end-tax.html: '공제 한도' 라벨이 '한도 적용 후 공제액'으로 바뀌고
  기본 한도와 전통시장·대중교통 추가 한도가 구분되어 표기되는지 확인합니다.

사용: python3 tests/page-check.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HANGUL = ROOT / "hangul-name.html"
TAX = ROOT / "year-end-tax.html"

CANVAS_STUB = r"""
var __ops = [];
function Grad(kind) { this.kind = kind; this.stops = []; }
Grad.prototype.addColorStop = function (o, c) { this.stops.push([o, c]); };

function Ctx() {
  this.fillStyle = '#000'; this.strokeStyle = '#000'; this.font = '10px sans-serif';
  this.textAlign = 'left'; this.textBaseline = 'alphabetic'; this.lineWidth = 1;
  this.shadowColor = 'transparent'; this.shadowBlur = 0; this.lineCap = 'butt';
  this.globalAlpha = 1;
}
function fs(c) {
  if (c && c.stops) return { grad: c.kind, stops: c.stops.map(function (s) { return s[1]; }) };
  return String(c);
}
function size(font) {
  var m = /(\d+(?:\.\d+)?)px/.exec(String(font));
  return m ? parseFloat(m[1]) : 10;
}
Ctx.prototype.beginPath = function () {};
Ctx.prototype.closePath = function () {};
Ctx.prototype.moveTo = function () {};
Ctx.prototype.lineTo = function () {};
Ctx.prototype.quadraticCurveTo = function () {};
Ctx.prototype.bezierCurveTo = function () {};
Ctx.prototype.arcTo = function () {};
Ctx.prototype.arc = function () {};
Ctx.prototype.ellipse = function () {};
Ctx.prototype.fill = function () {};
Ctx.prototype.stroke = function () {};
Ctx.prototype.save = function () {};
Ctx.prototype.restore = function () {};
Ctx.prototype.translate = function () {};
Ctx.prototype.rotate = function () {};
Ctx.prototype.scale = function () {};
Ctx.prototype.setLineDash = function () {};
Ctx.prototype.fillRect = function (x, y, w, h) {
  __ops.push({ t: 'rect', x: x, y: y, w: w, h: h, fill: fs(this.fillStyle) });
};
Ctx.prototype.strokeRect = function () {};
Ctx.prototype.fillText = function (s, x, y) {
  __ops.push({ t: 'text', s: String(s), x: x, y: y, fill: fs(this.fillStyle), size: size(this.font), align: this.textAlign });
};
Ctx.prototype.measureText = function (s) { return { width: String(s).length * size(this.font) * 0.62 }; };
Ctx.prototype.createLinearGradient = function () { return new Grad('linear'); };
Ctx.prototype.createRadialGradient = function () { return new Grad('radial'); };

var __themeHandlers = {};
var __elements = {};
function El(id, tag) {
  this.id = id; this.tagName = tag || 'div'; this.value = ''; this.innerHTML = ''; this.textContent = '';
  this.checked = false; this.style = {}; this.attrs = {};
  this._on = {};
}
El.prototype.addEventListener = function (t, f) { (this._on[t] = this._on[t] || []).push(f); };
El.prototype.setAttribute = function (k, v) { this.attrs[k] = v; };
El.prototype.getAttribute = function (k) { return this.attrs[k]; };
El.prototype.scrollIntoView = function () {};
El.prototype.querySelectorAll = function () { return []; };
El.prototype.appendChild = function () {};
El.prototype.remove = function () {};
El.prototype.click = function () {};
El.prototype.classList = { add: function () {}, remove: function () {} };

var __canvas = new El('card', 'canvas');
var __ctx = new Ctx();
__canvas.getContext = function () { return __ctx; };
__canvas.toBlob = function () {};
__elements['card'] = __canvas;

var __themeBtns = ['neon', 'hanok', 'blossom', 'minhwa'].map(function (name) {
  var b = new El('theme-' + name, 'button');
  b.attrs['data-theme'] = name;
  b.addEventListener = function (t, f) { if (t === 'click') __themeHandlers[name] = f; };
  return b;
});

var document = {
  getElementById: function (id) {
    if (id === 'card') return __canvas;
    if (!__elements[id]) __elements[id] = new El(id);
    return __elements[id];
  },
  querySelectorAll: function (sel) { return sel === '.theme' ? __themeBtns : []; },
  createElement: function (tag) { return new El('', tag); },
  body: new El('body', 'body'),
  fonts: null
};
var window = globalThis;
var location = { href: 'https://whitemission90-ui.github.io/Moneycalc/hangul-name.html' };
var navigator = { clipboard: null };
function drawTheme(name) {
  __ops.length = 0;
  __themeHandlers[name]();
  return __ops.slice();
}
"""

DOM_STUB = r"""
var Intl = { NumberFormat: function (loc) { this.format = function (n) {
  var s = String(Math.round(Number(n))), out = '', i;
  var neg = s.charAt(0) === '-'; if (neg) s = s.slice(1);
  for (i = 0; i < s.length; i++) {
    if (i && (s.length - i) % 3 === 0) out += ',';
    out += s.charAt(i);
  }
  return (neg ? '-' : '') + out;
}; } };
var __elements = {};
function El(id) { this.id = id; this.value = ''; this.innerHTML = ''; this.textContent = ''; this.checked = false; this.style = {}; this._on = {}; }
El.prototype.addEventListener = function (t, f) { (this._on[t] = this._on[t] || []).push(f); };
El.prototype.setAttribute = function () {};
El.prototype.getAttribute = function () {};
El.prototype.scrollIntoView = function () {};
El.prototype.appendChild = function () {};
El.prototype.remove = function () {};
El.prototype.click = function () {};
El.prototype.classList = { add: function () {}, remove: function () {} };
var document = {
  getElementById: function (id) {
    if (!__elements[id]) __elements[id] = new El(id);
    return __elements[id];
  },
  querySelectorAll: function () { return []; },
  createElement: function () { return new El(''); },
  body: new El('body')
};
var window = globalThis;
var location = { href: 'https://whitemission90-ui.github.io/Moneycalc/year-end-tax.html' };
var navigator = { clipboard: null };
"""

TAX_INPUTS = {
    "gross": "5000", "credit": "1500", "check": "600", "market": "0",
    "transit": "0", "kids": "0", "rent": "70", "months": "12", "householder": True,
}


def extract(html: str, script_id: str, path: Path) -> str:
    m = re.search(r'<script id="%s">(.*?)</script>' % script_id, html, re.S)
    if not m:
        raise SystemExit("%s 에서 <script id=\"%s\"> 를 찾지 못했습니다" % (path.name, script_id))
    return m.group(1)


def check_hangul(ctx) -> list:
    checks = []

    def ok(name, cond, detail=""):
        checks.append((bool(cond), name, detail))

    ops = {}

    def draw(theme):
        ops[theme] = json.loads(ctx.eval("JSON.stringify(drawTheme(%s))" % json.dumps(theme)))

    for theme in ("neon", "hanok", "blossom", "minhwa"):
        draw(theme)

    texts = lambda theme: [o for o in ops[theme] if o["t"] == "text"]

    def lines(theme):
        """spaced()는 글자를 하나씩 fillText로 그리므로 같은 y의 연속 글자를 한 줄로 합칩니다."""
        out = []
        for o in texts(theme):
            if out and abs(out[-1]["y"] - o["y"]) < 0.5:
                out[-1]["s"] += o["s"]
            else:
                out.append({"y": o["y"], "s": o["s"]})
        return out

    # 1) 네 테마 모두 라벨·이름·로마자·칩·푸터 문구가 그려진다 (렌더 예외 없음)
    for theme in ("neon", "hanok", "blossom", "minhwa"):
        s = " ".join(t["s"] for t in lines(theme))
        ok("%s: 상단 라벨 KOREAN NAME CARD 렌더" % theme, "KOREAN NAME CARD" in s)
        ok("%s: 하단 도메인 문구 렌더" % theme, "HANGUL-NAME.MONEYCALC" in s)
        ok("%s: 이름 카드 본문 렌더" % theme, any(t["y"] > 400 for t in texts(theme)))

    # 2) 한옥 크림: 상단 라벨이 지붕 띠(y 125~266) 위에 놓이지 않는다
    hanok = lines("hanok")
    label = [t for t in hanok if t["s"] == "KOREAN NAME CARD"]
    theme_line = [t for t in hanok if t["s"].startswith("한옥 크림")]
    ok("hanok: 상단 라벨 1줄이 지붕 아래(y>=300)에 그려짐",
       label and label[0]["y"] >= 300, "y=%s" % (label[0]["y"] if label else None))
    ok("hanok: 테마명 라벨이 지붕 아래(y>=300)에 그려짐",
       theme_line and theme_line[0]["y"] >= 300, "y=%s" % (theme_line[0]["y"] if theme_line else None))
    on_roof = [t for t in hanok if 120 <= t["y"] <= 280]
    ok("hanok: 지붕 띠(120~280)에 겹치는 글자 없음", not on_roof,
       "overlap=%s" % [t["s"] for t in on_roof])

    # 3) 네온: 하단 도메인 문구가 스카이라인 창문 위가 아니라 어두운 띠 위에 놓인다
    neon = ops["neon"]
    neon_lines = []
    for i, o in enumerate(neon):
        if o["t"] != "text":
            continue
        if neon_lines and abs(neon_lines[-1][1] - o["y"]) < 0.5:
            neon_lines[-1][2] += o["s"]
        else:
            neon_lines.append([i, o["y"], o["s"]])
    footer_line = next((ln for ln in neon_lines if ln[2].startswith("HANGUL-NAME.MONEYCALC")), None)
    footer_i = footer_line[0] if footer_line else None
    window_i = [i for i, o in enumerate(neon)
                if o["t"] == "rect" and isinstance(o["fill"], str) and "255,62,165" in o["fill"]]
    scrim = [i for i, o in enumerate(neon)
             if o["t"] == "rect" and isinstance(o["fill"], dict)
             and o["y"] <= 1200 and o["y"] + o["h"] >= 1300]
    footer_y = footer_line[1] if footer_line else None
    ok("neon: 하단 도메인 문구 렌더", footer_i is not None, "y=%s" % footer_y)
    ok("neon: 푸터 뒤 어두운 스크림(그라디언트) 있음", bool(scrim))
    if footer_i is not None and scrim:
        ok("neon: 스크림이 창문·건물을 덮은 뒤에 그려짐",
           scrim[-1] > (max(window_i) if window_i else -1) and scrim[-1] < footer_i,
           "scrim=%s windows_max=%s footer=%s" % (scrim[-1], max(window_i) if window_i else None, footer_i))
        stops = neon[scrim[-1]]["fill"]["stops"]
        ok("neon: 스크림이 거의 불투명한 어두운 색", stops and "rgba(8,10,24" in stops[-1],
           "last_stop=%s" % (stops[-1] if stops else None))

    # 4) 나머지 테마는 상단 라벨이 그대로 상단 여백(y<200)
    for theme in ("neon", "blossom", "minhwa"):
        lab = [t for t in lines(theme) if t["s"] == "KOREAN NAME CARD"]
        ok("%s: 상단 라벨 위치 유지(y<200)" % theme, lab and lab[0]["y"] < 200,
           "y=%s" % (lab[0]["y"] if lab else None))

    return checks


def check_tax(ctx) -> list:
    checks = []

    def ok(name, cond, detail=""):
        checks.append((bool(cond), name, detail))

    rows = ctx.eval("document.getElementById('cardRows').innerHTML")
    ok("year-end-tax: 결과 표가 렌더됨", "row" in rows, "len=%d" % len(rows))
    ok("year-end-tax: '한도 적용 후 공제액' 라벨 표기", "한도 적용 후 공제액" in rows)
    ok("year-end-tax: 옛 '공제 한도' 라벨 제거", ">공제 한도<" not in rows)
    ok("year-end-tax: 기본 한도와 추가 한도를 구분 표기",
       "기본 한도 300만 원" in rows and "추가 한도 300만 원" in rows, "")
    ok("year-end-tax: 추가 한도 적용 범위 설명", "전통시장·대중교통 사용분만" in rows)
    ok("year-end-tax: 남은 여력 표기", "남은 여력" in rows and "825,000원" in rows and "3,000,000원" in rows,
       "")
    ok("year-end-tax: 한도 적용 후 공제액 값", "2,175,000원" in rows)
    ok("year-end-tax: 공제 합계는 한도 적용 전 값", "한도 적용 전 카드별 공제 합계" in rows)

    return checks


def main() -> int:
    try:
        import quickjs  # type: ignore
    except ImportError:
        raise SystemExit("quickjs 모듈이 필요합니다: pip install quickjs")

    checks = []

    # ---------- hangul-name.html ----------
    html = HANGUL.read_text(encoding="utf-8")
    ctx = quickjs.Context()
    ctx.eval(CANVAS_STUB)
    ctx.eval(extract(html, "kh-core", HANGUL))
    ctx.eval(extract(html, "kh-ui", HANGUL))
    checks += check_hangul(ctx)

    # ---------- year-end-tax.html ----------
    html = TAX.read_text(encoding="utf-8")
    ctx = quickjs.Context()
    ctx.eval(DOM_STUB)
    ctx.eval(extract(html, "tax-core", TAX))
    for k, v in TAX_INPUTS.items():
        if isinstance(v, bool):
            ctx.eval("document.getElementById(%s).checked = %s;" % (json.dumps(k), "true" if v else "false"))
        else:
            ctx.eval("document.getElementById(%s).value = %s;" % (json.dumps(k), json.dumps(v)))
    ctx.eval(extract(html, "tax-ui", TAX))
    checks += check_tax(ctx)

    failed = [c for c in checks if not c[0]]
    for good, name, detail in checks:
        print(("  ok   " if good else "  FAIL ") + name + (("  [" + detail + "]") if detail and not good else ""))
    print("\n%d/%d 통과" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
