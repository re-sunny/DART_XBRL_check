# K-IFRS XBRL 공시 최적화 분석 플랫폼

**XBRL-QA AutoPro Engine** — 금융감독원(DART) 공시 데이터 실시간 수집, 다차원 피벗 분석, K-IFRS 정합성 자동 검증 및 DSD 대사 엔진을 제공하는 FastAPI 기반 풀스택 플랫폼입니다.

---

## 🌟 개발 동기 및 비전

* **직무 적합성 증명**: XBRL/DSD 소프트웨어 테스트 및 실제 공시 사례 기반 테스트 케이스 작성 직무에 맞추어, 공시 작성자가 자주 범하는 회계 정합성 및 택사노미 태깅 오류를 소프트웨어 차원에서 자동 진단(Rule Validation)하는 엔진을 설계했습니다.
* **기술적 해결책**: 대용량 XML 구조의 XBRL 데이터를 Pandas 데이터프레임으로 변환하여, 사용자가 보기 쉬운 2차원 표로 피벗하고 대사 검증(Reconciliation)을 자동화하였습니다.
* **계정과목 정밀 매핑**: DART Taxonomy 레이블 정의보다 우선하는 `FORCE_OVERRIDE_MAP`을 통해 감가상각비/퇴직급여/단기차입금 등 중복 발생 계정과목에 대해 문맥 기반(손익/현금흐름/주석)의 정밀 한국어 라벨을 적용합니다.

---

## 🛠️ 기술 스택 (Tech Stack)

| 구분 | 기술 |
|---|---|
| **Backend** | FastAPI (Python 3.11+), Uvicorn, Pandas, openpyxl, lxml |
| **Frontend** | HTML5, Vanilla CSS3 (다크 모드 반응형), Vanilla ES6 JavaScript |
| **외부 API** | 금융감독원 OpenDART API (실시간 XBRL ZIP 수집) |
| **배포** | Render (PaaS), Vercel (Serverless) |

---

## 📂 프로젝트 구조 (Directory Layout)

```
XBRL/
├── .env                         # ⚠️ API 키 등 민감정보 (커밋 금지)
├── .env.example                 # .env 설정 예시 템플릿 (커밋용)
├── .gitignore                   # Git 제외 파일 목록
├── requirements.txt             # 파이썬 의존성 패키지 정의
├── mock_dart_disclosure.xbrl    # 데모 데이터 (Consolidated/Separate DART 공시)
├── render.yaml                  # Render 클라우드 서비스 블루프린트
├── vercel.json                  # Vercel Serverless 배포 설정
├── README.md
├── backend/
│   ├── main.py                  # FastAPI 앱 및 엔드포인트 (파싱, 검증, 수출)
│   ├── parser.py                # XML → Pandas DataFrame → 2D Pivot 핵심 파서
│   ├── validator.py             # K-IFRS 회계 공식 정합성 및 Negated Sign 룰셋
│   ├── diff_engine.py           # DataFrame 대조 기반 자동 대사 엔진 (Diff Checker)
│   ├── dsd_converter.py         # DSD 파싱 및 Excel ↔ XBRL 상호변환 엔진
│   ├── exporter.py              # 정제 테이블 → 회계 서식 Excel(.xlsx) 렌더링
│   ├── corp_searcher.py         # 기업명 → corp_code 변환 유틸
│   ├── corp_codes.json          # DART 기업코드 매핑 캐시
│   ├── search_xbrl_reports.py   # 특정 기업 DART 공시 중 XBRL 첨부 보고서 검색
│   └── cache/                   # DART 실시간 수집 XBRL ZIP 캐시 (커밋 제외)
└── frontend/
    ├── index.html               # SPA 메인 대시보드 마크업
    ├── style.css                # 다크 모드 / 그리드 / 타임라인 CSS 디자인
    └── app.js                   # API 통신, 파일 업로드, 동적 컴포넌트 렌더러
```

---

## ⚙️ 환경 설정 (Environment Setup)

### 1) `.env` 파일 생성

프로젝트 루트에서 `.env.example`을 복사하여 `.env` 파일을 생성하고, 실제 DART API 키를 입력합니다.

```bash
cp .env.example .env
```

`.env` 파일 내용:
```
DART_API_KEY=your_dart_opendart_api_key_here
```

> **API 키 발급**: [금융감독원 OpenDART](https://opendart.fss.or.kr/) > OpenDART > 인증키 신청/관리

---

## 🚀 실행 방법 (Quick Start)

### 1) 패키지 설치

```bash
pip install -r requirements.txt
```

### 2) 서버 실행

```bash
# backend/ 디렉토리에서 실행
python main.py
```

서버 가동 후 브라우저에서 접속: **`http://127.0.0.1:8000/`**

---

## 📡 DART Open API 실시간 수집 연동

사용자의 DART API Key와 기업명(또는 14자리 공시 접수번호 `rcept_no`)을 기반으로 DART 클라우드에서 XBRL 원천 ZIP 파일을 메모리 스트림(`BytesIO`)으로 직접 다운로드하여 즉시 파싱합니다.

**실시간 검증 예시:**
* 삼성전자 2023 사업보고서 (`20240312000736`): 7,658개 Facts, 2,790개 Contexts를 3초 이내 2D 피벗 및 QA 검사.
* SK하이닉스 2023 사업보고서 (`20240321000629`): 실시간 원격 다운로드 및 검증 지원.

---

## � 핵심 기능 요약

### 1) 계정과목 최우선 오버라이드 엔진 (`FORCE_OVERRIDE_MAP`)
DART Taxonomy 레이블 파일(`_lab-ko.xml`)의 원본 정의보다 우선하여 강제 적용되는 정밀 한국어 매핑 사전입니다.

| XBRL 태그 | 표시 라벨 | 분류 |
|---|---|---|
| `DepreciationExpense` | 감가상각비 | 손익계산서 |
| `DepreciationExpenseSellingGeneralAdministrativeExpenses` | 감가상각비(판관비) | 손익계산서 |
| `DepreciationPropertyPlantAndEquipment` | [주석] 유형자산 감가상각비 | 주석 |
| `AdjustmentsForDepreciationExpense` | [현금흐름] 감가상각비 조정 | 현금흐름표 |
| `ProvisionForSeveranceIndemnities` | 퇴직급여(손익) | 손익계산서 |
| `AdjustmentsForProvisionForSeveranceIndemnities` | [현금흐름] 퇴직급여 조정 | 현금흐름표 |
| `ProfitLoss` | 분기순이익 | 손익계산서 |
| `ProfitLossAttributableToOwnersOfParent` | 지배기업 소유주귀속 순이익 | 손익계산서 |
| `ForeignExchangeGain` | 외환차익 | 손익계산서 |
| `ForeignExchangeLoss` | 외환차손 | 손익계산서 |

*(전체 45개+ 규칙은 `backend/parser.py` → `FORCE_OVERRIDE_MAP` 참조)*

### 2) DSD / XBRL ↔ Excel 변환 엔진
* **DSD 파싱**: BeautifulSoup 기반 DART DSD XML 구조 분석 및 트리 계층 시각화.
* **Excel → XBRL 역변환**: 2D Excel 격자를 K-IFRS 표준 XBRL XML 인스턴스로 자동 변환.
* **FSS DART 공시 패키지 ZIP 생성**: `.xbrl`, `.xsd`, `.dsd`, `.xml`, `.ixd` + 5대 링크베이스(`_pre`, `_def`, `_cal`, `_lab-ko`, `_lab-en`) 자동 패키징.

### 3) 자동 대사 엔진 (Diff Checker)
Draft 버전과 Audited 버전 XBRL을 비교하여 수치 변경, 추가/삭제 계정을 1초 이내 자동 감지.

### 4) Rule-based QA 검증 엔진 (Validator)
| 검증 규칙 | 세부 내용 |
|---|---|
| 대차균형 | `자산 = 부채 + 자본` 등식 검증 |
| 음수 부호 위반 | 매출원가·판관비 등 비용 항목의 음수 기입 적발 |
| 세부 합계 검산 | `유동자산 + 비유동자산 = 자산총계` 등 세부 연산 검증 |

---

## ☁️ 배포 가이드 (Deployment)

### Render (권장)
```
Build Command: pip install -r requirements.txt
Start Command: uvicorn backend.main:app --host 0.0.0.0 --port $PORT
환경변수: DART_API_KEY 를 Render 대시보드 Environment에 직접 입력
```

### Vercel
루트의 `vercel.json` 설정에 따라 static 리소스 라우팅 및 `@vercel/python` 빌더가 자동 적용됩니다.

---

## 💡 포트폴리오 활용 포인트

> *"XBRL 공시 작성기에서 발생할 수 있는 주요 에러(대차대조 불일치, 비용 부호 오기입, 계정과목 중복 라벨)에 대응하는 자동화 QA 엔진을 Python/FastAPI 기반으로 구현하였습니다. 특히 DART Taxonomy 원본 레이블보다 우선 적용되는 FORCE_OVERRIDE_MAP을 설계하여 감가상각비·퇴직급여 등 20여 개의 중복 계정에 문맥별(손익/현금흐름/주석) 정밀 라벨을 부여하고, FSS 검사기 표준을 만족하는 공시 ZIP 패키지 익스포트 기능을 완성했습니다."*
