# AI Affiliate Growth Agent

쿠팡 파트너스 운영자가 반복하는 **상품 탐색 → 콘텐츠 초안 → 링크 생성 → 공개 페이지 게시** 작업을 줄이기 위한 개인용 도구입니다.
쿠팡 파트너스 Open API, RAG, LangGraph Agent를 직접 연결해 보면서 만들었습니다.

> 쿠팡과 관련 없는 개인 프로젝트이며, 쿠팡의 공식 서비스가 아닙니다.

## 무엇을 하나

| 기능 | 설명 |
|---|---|
| 상품 탐색 | 카테고리 베스트(최대 100개), 골드박스, 키워드 검색(최대 10개)을 한 화면에서 조회 |
| 딥링크 | 상품 카드에서 한 번에 단축 링크 생성 후 고지 문구와 함께 복사 |
| 콘텐츠 초안 | 블로그 글, 유튜브 쇼츠·인스타 릴스 제작 초안, 샤오홍슈 노트. 지식 문서(RAG)를 참고하고 고지 문구·업로드 체크리스트는 코드가 붙임 |
| AI 질문 (Agent) | 질문에 맞는 도구(베스트 조회, 검색, 딥링크, 지식 검색)를 GPT가 스스로 골라 실행 |
| 공개 페이지 | 직접 고른 상품(픽)만 모아 서버 없이 올릴 수 있는 정적 페이지로 빌드 |
| 실행 기록 | 질문마다 어떤 도구를 어떤 입력으로 호출했는지, 성공 여부와 소요 시간을 DB에 저장 |

## 구조

```mermaid
flowchart LR
  subgraph PC["내 컴퓨터 (관리 도구)"]
    UI["Vue 3 관리 화면"] --> API["FastAPI"]
    API --> AG["Agent (LangGraph)"]
    API --> CT["콘텐츠 초안 파이프라인"]
    AG --> RAG["RAG 검색"]
    RAG --> DB[("PostgreSQL + pgvector")]
    AG --> DB
    API --> JSON["public_topics.json (내 픽)"]
  end
  API -->|"HMAC 서명"| CP["쿠팡 파트너스 API"]
  AG --> OA["OpenAI"]
  CT --> OA
  RAG --> OA
  JSON -->|"npm run build:static"| SITE["dist-static (정적 파일)"]
  SITE --> HOST["정적 호스팅"] --> V["방문자"] --> CPS["쿠팡 상품 페이지 (파트너스 링크)"]
```

관리 도구는 내 컴퓨터에서만 실행하고, 공개되는 쪽에는 **API 키·DB·AI가 없습니다.**
자세한 그림은 [docs/architecture.html](docs/architecture.html)에 있습니다.

## 기술 스택

- **Backend**: Python, FastAPI, SQLAlchemy(asyncpg), httpx
- **AI**: LangGraph, OpenAI(`gpt-4o-mini`, `text-embedding-3-small`), tiktoken
- **DB**: PostgreSQL + pgvector (Docker Compose)
- **Frontend**: Vue 3, Vite
- **Test**: pytest, pytest-asyncio, respx

## 설계에서 신경 쓴 점

1. **Agent와 고정 파이프라인을 구분했습니다.** 무엇을 할지 모르는 질문만 Agent에 맡기고, 순서가 매번 같은 콘텐츠 초안은 "검색 → GPT 1회 → 코드 후처리"로 만들었습니다. 더 싸고 예측 가능합니다.
2. **검증은 AI가 아니라 코드가 합니다.** 고지 문구·링크·체크리스트는 코드가 붙이고, 초안에 상품 정보에 없는 수치(예: 용량)나 클릭을 유도하는 문장이 있으면 경고합니다.
3. **도구는 AI와 분리해 테스트합니다.** 쿠팡 호출은 `CoupangService` 뒤에 두고, 테스트에서는 가짜 서비스·가짜 임베딩·가짜 LLM으로 바꿉니다. 외부 API와 DB 없이 `pytest`가 돌아갑니다.
4. **도구 호출을 전부 기록합니다.** 입력, 출력, 성공/실패, 소요 시간이 저장되어 `GET /agent/sessions/{id}`로 다시 볼 수 있습니다.
5. **문서에 없는 API 스키마는 추측하지 않았습니다.** 인증(HMAC)과 각 응답 형식은 공식 문서와 실제 호출 결과로 확인한 뒤에 구현했습니다.
6. **관리 화면과 공개 페이지를 분리했습니다.** 공개 빌드는 별도 설정으로 만들어 관리용 코드와 키가 포함되지 않습니다.

## 겪은 문제와 해결

| 문제 | 원인 | 해결 |
|---|---|---|
| DB 연결이 계속 실패 | PC에 이미 설치된 PostgreSQL이 5432 포트를 쓰고 있어 연결이 그쪽으로 감 | Docker를 5433 포트로 변경, 오류 추적을 위해 원시 소켓으로 응답 확인 |
| 한글 청크 경계에서 글자가 깨짐 | tiktoken이 한글을 바이트 단위로 쪼개 토큰 경계에서 문자가 잘림 | 토큰 인덱스로 자르지 않고 문단·단어 단위로 묶도록 스플리터 수정, 회귀 테스트 추가 |
| Agent가 없는 상품 ID를 만들어냄 | 구현되지 않은 도구를 호출하면 GPT가 인자를 지어냄 | 미구현 도구를 목록에서 제외, 프롬프트에 "인자를 지어내지 않기" 규칙 |
| "이번 달"을 2023년으로 계산 | LLM이 오늘 날짜를 모름 | 시스템 프롬프트에 오늘 날짜 주입 |
| 같은 실패 도구를 반복 호출 | 실패 사실을 모델이 반복 시도로 해결하려 함 | "같은 인자로 실패한 도구는 재시도하지 않기" 규칙, 실행 기록으로 확인 |
| 초안에 없는 수치가 생김 | 글이 길어질수록 모델이 용량·수량을 지어냄 | 입력 정보에 없는 수치를 코드로 찾아 경고 |

## 시작하기

### 준비

- Python 3.10+, Node.js 20.19+, Docker Desktop
- 쿠팡 파트너스 Open API 키 (Access Key, Secret Key)
- OpenAI API 키

### 설정

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
npm install --prefix frontend
cp .env.example .env     # 값을 채워주세요
```

| 환경변수 | 용도 |
|---|---|
| `COUPANG_ACCESS_KEY`, `COUPANG_SECRET_KEY`, `COUPANG_PARTNER_ID` | 쿠팡 파트너스 Open API |
| `OPENAI_API_KEY` | Agent, 콘텐츠 초안, 임베딩 |
| `DATABASE_URL` | PostgreSQL 연결 (기본값은 Docker Compose의 5433 포트) |
| `AGENT_MODEL`, `CONTENT_MODEL` | 사용할 모델 (선택) |

`.env`는 저장소에 올라가지 않습니다. 키를 코드나 로그에 남기지 않습니다.

### 실행

```powershell
docker compose up -d                   # DB
python scripts/ingest_knowledge.py     # knowledge/ 문서를 벡터로 저장 (처음 한 번)
uvicorn app.main:app --reload          # 백엔드 :8000  (API 문서: /docs)
npm run dev --prefix frontend          # 관리 화면 :5173
```

> DB는 호스트 5433 포트를 씁니다. PC에 PostgreSQL이 이미 5432를 쓰고 있어도 충돌하지 않게 하기 위해서입니다.

### 공개 페이지 만들기

```powershell
npm run build:static --prefix frontend
```

`frontend/dist-static/`(index.html, assets, topics.json)을 정적 호스팅에 올리면 됩니다.
내 픽은 관리 화면에서 고르며 `public_topics.json`에 저장됩니다(커밋되지 않음, 없으면 `public_topics.example.json` 사용).

### 테스트

```powershell
pytest
```

## 폴더 구조

```text
app/
  api/          FastAPI 라우터
  agent/        LangGraph 그래프, AI용 도구, 프롬프트, 실행 기록
  services/     쿠팡 클라이언트(HMAC), 콘텐츠 초안, 공개 페이지 설정
  tools/        쿠팡·RAG 도구 (AI와 분리)
  rag/          loader → splitter → embeddings → store → retriever
  models/       SQLAlchemy 테이블
  repository/   실행 기록 저장·조회
frontend/       Vue 관리 화면 + 공개 페이지(별도 빌드)
knowledge/      RAG에 넣는 글쓰기 기준 문서 (예시)
scripts/        지식 문서 적재
tests/          pytest
docs/           구성도
```

## 쿠팡 파트너스 이용 시 주의

이 도구를 쓰기 전에 쿠팡 파트너스 약관과 운영정책, Open API 이용약관을 확인하세요. 코드에는 다음을 반영했습니다.

- 상품 추천 게시물에는 **파트너스 활동 고지 문구**를 반드시 넣습니다.
- 클릭을 요청하거나 유도하는 문장을 쓰지 않도록 하고, 있으면 경고합니다.
- 검색 결과를 "판매 순위"처럼 표시하지 않습니다. 순위 표시는 쿠팡이 제공한 카테고리 베스트에만 씁니다.
- 클릭수·전환율 같은 실적 상세는 외부에 공개하면 안 됩니다. 스크린샷에도 넣지 마세요.
- API로 받은 데이터를 저장·게시하는 범위, 상품 이미지 사용 여부는 약관에 따라 달라질 수 있어 **직접 확인이 필요**합니다.
- 공개하는 페이지는 파트너스에 미디어로 등록해야 합니다.

## 현재 상태와 계획

- 동작: 상품 조회, 딥링크, RAG, Agent, 콘텐츠 초안, 공개 페이지 빌드
- 미구현: **실적 조회**(`reports` API). 도구 틀만 있고 쿠팡 문서 확인 후 연결할 예정입니다.
- 계획: 실적 데이터를 보고 상품을 추천하는 Agent 시나리오, 평가셋(도구 선택 정확도·환각 여부)
