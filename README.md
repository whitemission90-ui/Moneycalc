# 머니탭 계산기 (Moneycalc)

한국 연봉 실수령액 · 프리랜서 3.3% 원천징수 · 미국주식 양도세·배당세를 한 페이지에서 계산하는 무료 웹 계산기입니다.

- 사이트: https://whitemission90-ui.github.io/Moneycalc/
- 검색엔진 색인: [sitemap.xml](https://whitemission90-ui.github.io/Moneycalc/sitemap.xml) · [robots.txt](https://whitemission90-ui.github.io/Moneycalc/robots.txt)
- 모든 계산은 방문자 브라우저 안에서만 처리되며 서버·회원가입·로그인이 없습니다.
- 계산 결과는 참고용 추정치이며 법적 효력이나 세무 자문이 아닙니다.
- 수익화: 쿠팡 파트너스 제휴 배너(아래 파일 목록의 `index.html` 제휴 영역). 제휴 고지 문구는 페이지 하단에 표시됩니다.

## 파일

| 파일 | 설명 |
| --- | --- |
| `index.html` | 계산기 본체(연봉 실수령액·프리랜서 3.3%·미국주식 세금) + 쿠팡 파트너스 제휴 배너 + 구조화 데이터(WebApplication·FAQPage) |
| `guide-salary.html` | 가이드 1 — 2026년 연봉 실수령액(4대보험 인상·연봉별 표·절세 6가지) + 계산기 CTA·쿠팡 파트너스 배너 |
| `guide-freelancer.html` | 가이드 2 — 프리랜서 3.3% 원천징수 환급(경비율·5월 신고 절차·환급 예시) + 계산기 CTA·쿠팡 파트너스 배너 |
| `guide-us-stock.html` | 가이드 3 — 미국주식 양도소득세 22%·배당소득세 15%(250만 원 공제·손익통산·결제일 기준) + 계산기 CTA·쿠팡 파트너스 배너 |
| `kbeauty-routine.html` | K-뷰티 루틴 빌더(영어) — 피부 타입·고민·예산 → AM/PM 4~5단계 루틴, 성분 충돌 경고, 1080×1350 PNG 루틴 카드 |
| `kbeauty-og.png` | 위 페이지 공유 미리보기 1200×630 |
| `rent-convert.html` | 전월세 전환율 계산기(법정 상한 5.25%·실질 전환율·보증금 조정·전세대출·총비용) |
| `privacy.html` | 개인정보처리방침(계산값 미전송, 광고·제휴 쿠키 안내) |
| `og-image.png` | 공유 미리보기 이미지 1200×630 |
| `sitemap.xml` | 검색엔진 색인용 사이트맵 |
| `robots.txt` | 크롤러 허용 규칙 + 사이트맵 위치 |

## 테스트

`rent-convert.html`의 계산 코어(`RentCore`)와 화면 출력을 검사하는 테스트가 `tests/`에 있습니다.
`hangul-name.html`의 카드 캔버스 그리기와 `year-end-tax.html`의 결과 표기 검사도 함께 있습니다.
외부 패키지 없이 QuickJS로 돌아갑니다(Node가 있으면 `node -e`로도 같은 테스트 파일을 사용할 수 있습니다).

```sh
pip install quickjs          # 최초 1회
python3 tests/run-tests.py   # 계산 코어 단위 테스트 (20개)
python3 tests/render-check.py  # 화면 렌더링 스모크 테스트 (25개) — 음수 보증금·전세보증금 상한·두 기준 표기
python3 tests/page-check.py    # 이름 카드·연말정산 표기 검사 (30개) — 한옥 테마 라벨 위치·네온 푸터 겹침·공제 한도 표기
```

## 배포

GitHub Pages(브랜치 `main`, 루트)로 배포됩니다. `main`에 푸시하면 1~2분 안에 반영됩니다.
