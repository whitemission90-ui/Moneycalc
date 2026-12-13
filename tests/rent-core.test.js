/*
 * RentCore 테스트 — 전월세 전환 계산기(rent-convert.html)의 계산 코어 검증
 *
 * 실행: node tests/rent-core.test.js  (또는 python3 tests/run-tests.py — QuickJS)
 * 이 파일은 엔진에 의존하지 않습니다. RentCore를 인자로 받아 결과 배열을 돌려줍니다.
 */
(function (global) {
  "use strict";

  var results = [];

  /* 만원 단위 편의 상수 */
  var MAN = 10000;

  function assert(cond, msg) {
    if (!cond) throw new Error(msg || "조건이 거짓입니다");
  }
  function num(v) {
    assert(typeof v === "number" && isFinite(v), "숫자가 아닙니다: " + v);
    return v;
  }
  function eq(actual, expected, label) {
    assert(actual === expected, (label || "값") + ": 기대 " + expected + ", 실제 " + actual);
  }
  function near(actual, expected, eps, label) {
    num(actual);
    var e = eps === undefined ? 1 : eps;
    assert(Math.abs(actual - expected) <= e,
      (label || "값") + ": 기대 " + expected + " ±" + e + ", 실제 " + actual);
  }
  function test(name, fn) {
    try {
      fn();
      results.push({ name: name, ok: true });
    } catch (err) {
      results.push({ name: name, ok: false, detail: String((err && err.message) || err) });
    }
  }

  /* 기본 조건 — 페이지 초기값과 같습니다: 전세 3억·월세보증금 3,000만·월세 70만·기준금리 3.25% */
  function baseInput() {
    return {
      jeonseDeposit: 30000 * MAN,
      monthlyDeposit: 3000 * MAN,
      monthly: 70 * MAN,
      baseRate: 3.25
    };
  }
  function withDelta(deltaManwon) {
    var v = baseInput();
    v.deltaDeposit = deltaManwon * MAN;
    return v;
  }

  global.runTests = function (RentCore) {
    results = [];
    assert(RentCore && typeof RentCore === "object", "RentCore를 불러오지 못했습니다");

    /* ---------------------------------------------------------------
     * 0. 기존 계산 (회귀)
     * --------------------------------------------------------------- */
    test("법정 상한: 기준금리 3.25% → 5.25%", function () {
      eq(RentCore.legalCapRate(3.25), 5.25, "상한");
    });

    test("법정 상한: 연 10% 한도 (기준금리 9% → 10%)", function () {
      eq(RentCore.legalCapRate(9), 10, "상한");
    });

    test("법정 상한: 기준금리 0% → 2%", function () {
      eq(RentCore.legalCapRate(0), 2, "상한");
    });

    test("월세 환산: 전환보증금 2억 7,000만 × 5.25% ÷ 12 = 1,181,250원", function () {
      eq(RentCore.monthlyRent(27000 * MAN, 5.25), 1181250, "월세");
    });

    test("역산: 월세 70만, 5.25% → 보증금 1억 6,000만", function () {
      near(RentCore.depositForMonthly(70 * MAN, 5.25), 16000 * MAN, 1, "보증금");
    });

    test("assess: 전환 대상 2억 7,000만 · 실질 전환율 3.11%", function () {
      var a = RentCore.assess(baseInput());
      eq(a.convertedDeposit, 27000 * MAN, "전환 대상");
      near(a.effectiveRate, 8400000 / 270000000 * 100, 1e-9, "실질 전환율");
      eq(a.capRate, 5.25, "상한");
      eq(a.capMonthly, 1181250, "상한 기준 월세");
      assert(a.overCap === false, "상한 이내여야 합니다");
    });

    test("assess: 월세보증금이 전세보증금을 넘으면 전세보증금으로 잘림", function () {
      var a = RentCore.assess({
        jeonseDeposit: 30000 * MAN, monthlyDeposit: 40000 * MAN,
        monthly: 70 * MAN, baseRate: 3.25
      });
      eq(a.monthlyDeposit, 30000 * MAN, "월세보증금");
      eq(a.convertedDeposit, 0, "전환 대상");
    });

    test("전세대출: 3억 × 80% × 4% → 월 80만, 손익분기 3.5%", function () {
      var lv = RentCore.loanVsRent({
        jeonseDeposit: 30000 * MAN, loanRatio: 80, loanRate: 4, monthly: 70 * MAN
      });
      eq(lv.loanAmount, 24000 * MAN, "대출금");
      eq(lv.monthlyInterest, 800000, "월 이자");
      near(lv.breakEvenRate, 3.5, 1e-9, "손익분기");
      eq(lv.cheaper, "rent", "유리한 쪽");
    });

    test("총비용: 예금금리 3% 포함 계산", function () {
      var tc = RentCore.totalCost({
        jeonseDeposit: 30000 * MAN, monthlyDeposit: 3000 * MAN, monthly: 70 * MAN,
        loanRatio: 80, loanRate: 4, depositRate: 3
      });
      eq(tc.interest, 800000, "대출이자");
      eq(tc.equity, 6000 * MAN, "내 돈");
      eq(tc.jeonseOpportunity, 150000, "전세 기회비용");
      eq(tc.jeonseTotal, 950000, "전세 총비용");
      eq(tc.rentOpportunity, 75000, "월세 보증금 기회비용");
      eq(tc.rentTotal, 775000, "월세 총비용");
      eq(tc.monthlyDiff, 175000, "차이");
      eq(tc.cheaper, "rent", "유리한 쪽");
      assert(tc.breakEvenDepositRate === null, "손익분기 예금금리는 계산 불가여야 합니다");
    });

    test("조정 한도: 기본 조건에서 −3,000만 ~ +2억 7,000만", function () {
      var lim = RentCore.depositLimits(baseInput());
      eq(lim.minDelta, -3000 * MAN, "하한");
      eq(lim.maxDelta, 27000 * MAN, "상한");
    });

    /* ---------------------------------------------------------------
     * 1. 경계: 보증금이 0원 미만이 되지 않는다 (−5,000 버튼)
     * --------------------------------------------------------------- */
    test("[경계1] 조정 −5,000만: 보증금 0원으로 잘리고 음수 표시 없음", function () {
      var r = RentCore.adjustDeposit(withDelta(-5000));
      eq(r.requestedDelta, -5000 * MAN, "요청 조정액");
      eq(r.clamped, "low", "잘림 방향");
      eq(r.appliedDelta, -3000 * MAN, "적용 조정액");
      eq(r.monthlyDepositAfter, 0, "조정 후 월세보증금");
      assert(r.monthlyDepositAfter >= 0, "월세보증금이 음수입니다");
      assert(r.capMonthlyAfter >= 0, "법정 상한 기준 월세가 음수입니다");
      assert(r.realMonthlyAfter >= 0, "내 전환율 기준 월세가 음수입니다");
    });

    test("[경계1] 조정 −5,000만: 남은 3,000만만 반영해 월세가 올라간다", function () {
      var r = RentCore.adjustDeposit(withDelta(-5000));
      near(r.capRentChange, 131250, 1e-6, "법정 상한 기준 월세 변화");
      eq(r.capMonthlyAfter, 831250, "법정 상한 기준 조정 후 월세");
      near(r.realMonthlyAfter, 777777.78, 0.01, "내 전환율 기준 조정 후 월세");
    });

    test("[경계1] 월세보증금이 이미 0원이면 어떤 감액도 적용되지 않는다", function () {
      var v = baseInput();
      v.monthlyDeposit = 0;
      v.deltaDeposit = -5000 * MAN;
      var r = RentCore.adjustDeposit(v);
      eq(r.clamped, "low", "잘림 방향");
      eq(r.appliedDelta, 0, "적용 조정액");
      eq(r.monthlyDepositAfter, 0, "조정 후 월세보증금");
      eq(r.capMonthlyAfter, 70 * MAN, "월세는 그대로");
      eq(r.realMonthlyAfter, 70 * MAN, "월세는 그대로");
    });

    /* ---------------------------------------------------------------
     * 2. 경계: 월세 보증금이 전세보증금을 넘지 않는다 (+30,000 입력)
     * --------------------------------------------------------------- */
    test("[경계2] 조정 +30,000만: 전세보증금 3억에서 멈춘다", function () {
      var r = RentCore.adjustDeposit(withDelta(30000));
      eq(r.requestedDelta, 30000 * MAN, "요청 조정액");
      eq(r.clamped, "high", "잘림 방향");
      eq(r.appliedDelta, 27000 * MAN, "적용 조정액");
      eq(r.monthlyDepositAfter, 30000 * MAN, "조정 후 월세보증금");
      assert(r.monthlyDepositAfter <= r.jeonseDeposit, "전세보증금을 넘었습니다");
    });

    test("[경계2] 조정 +30,000만: 조정 후 월세는 두 기준 모두 0원", function () {
      var r = RentCore.adjustDeposit(withDelta(30000));
      eq(r.monthlyDepositAfter, r.jeonseDeposit, "보증금 = 전세보증금");
      eq(r.capMonthlyAfter, 0, "법정 상한 기준 조정 후 월세");
      eq(r.realMonthlyAfter, 0, "내 전환율 기준 조정 후 월세");
      assert(r.capRentFloored === true, "법정 상한 기준은 0원에서 잘려야 합니다");
      assert(r.realMonthlyAfter === 0, "내 전환율 기준 월세도 0원이어야 합니다");
    });

    test("[경계2] 한도 안의 증액은 그대로 적용된다 (+1,000만)", function () {
      var r = RentCore.adjustDeposit(withDelta(1000));
      assert(r.clamped === null, "잘리면 안 됩니다");
      eq(r.appliedDelta, 1000 * MAN, "적용 조정액");
      eq(r.monthlyDepositAfter, 4000 * MAN, "조정 후 월세보증금");
    });

    /* ---------------------------------------------------------------
     * 3. 경계: 조정 후 월세를 두 기준으로 각각 표기
     * --------------------------------------------------------------- */
    test("[경계3] 조정 +5,000만: 법정 상한 481,250원 / 내 전환율 570,370원", function () {
      var r = RentCore.adjustDeposit(withDelta(5000));
      eq(r.capRate, 5.25, "법정 상한");
      near(r.effectiveRate, 8400000 / 270000000 * 100, 1e-9, "내 조건 전환율");
      eq(r.capMonthlyAfter, 481250, "법정 상한 기준 조정 후 월세");
      near(r.realMonthlyAfter, 570370.37, 0.01, "내 전환율 기준 조정 후 월세");
      assert(Math.round(r.realMonthlyAfter) === 570370, "화면 표기값은 570,370원이어야 합니다");
      assert(r.capMonthlyAfter !== r.realMonthlyAfter, "두 기준 값이 같으면 구분이 무의미합니다");
    });

    test("[경계3] 두 기준의 값은 각 전환율로 계산된다", function () {
      var r = RentCore.adjustDeposit(withDelta(5000));
      var capExpect = 70 * MAN - 5000 * MAN * 5.25 / 100 / 12;
      var realExpect = 70 * MAN - 5000 * MAN * (8400000 / 270000000 * 100) / 100 / 12;
      near(r.capMonthlyAfter, capExpect, 1e-6, "법정 상한 기준");
      near(r.realMonthlyAfter, realExpect, 1e-6, "내 전환율 기준");
      near(r.capRentChange, -218750, 1e-6, "법정 상한 기준 변화");
      near(r.realRentChange, -129629.63, 0.01, "내 전환율 기준 변화");
    });

    /* ---------------------------------------------------------------
     * 4. 불변식 전수 확인
     * --------------------------------------------------------------- */
    test("[불변식] 어떤 입력에도 보증금·월세는 0 이상, 상한 이하", function () {
      var jeonseList = [0, 5000 * MAN, 30000 * MAN];
      var depList = [0, 1000 * MAN, 3000 * MAN];
      var deltaList = [-1000000000, -3000 * MAN - 1, -1000 * MAN, 0, 1, 5000 * MAN, 27000 * MAN + 1, 1000000000];
      var i, j, k, v, r;
      for (i = 0; i < jeonseList.length; i++) {
        for (j = 0; j < depList.length; j++) {
          for (k = 0; k < deltaList.length; k++) {
            v = {
              jeonseDeposit: jeonseList[i],
              monthlyDeposit: depList[j],
              monthly: 70 * MAN,
              baseRate: 3.25,
              deltaDeposit: deltaList[k]
            };
            r = RentCore.adjustDeposit(v);
            var before = Math.min(v.monthlyDeposit, v.jeonseDeposit);
            var label = "jeonse=" + v.jeonseDeposit + " dep=" + v.monthlyDeposit + " delta=" + v.deltaDeposit;
            assert(r.monthlyDepositAfter >= 0, label + " 보증금 음수");
            assert(r.monthlyDepositAfter <= Math.max(v.jeonseDeposit, 0), label + " 전세보증금 초과");
            assert(r.monthlyDepositAfter === before + r.appliedDelta, label + " 보증금 합이 맞지 않음");
            assert(r.capMonthlyAfter >= 0 && r.realMonthlyAfter >= 0, label + " 월세 음수");
            assert(r.appliedDelta >= r.minDelta && r.appliedDelta <= r.maxDelta, label + " 한도 밖");
            if (r.clamped === null) eq(r.appliedDelta, v.deltaDeposit, label + " 적용액");
            num(r.capMonthlyAfter);
          }
        }
      }
    });

    test("[불변식] 조정액 0이면 모든 값이 현재 조건 그대로", function () {
      var r = RentCore.adjustDeposit(withDelta(0));
      eq(r.clamped, null, "잘림");
      eq(r.appliedDelta, 0, "적용액");
      eq(r.monthlyDepositAfter, 3000 * MAN, "보증금");
      eq(r.capMonthlyAfter, 70 * MAN, "법정 상한 기준 월세");
      eq(r.realMonthlyAfter, 70 * MAN, "내 전환율 기준 월세");
    });

    return results;
  };
})(typeof globalThis !== "undefined" ? globalThis : this);
