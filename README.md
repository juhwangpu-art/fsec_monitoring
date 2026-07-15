# fsec 공지사항 → Notion 동기화

금융보안원(`fsec.or.kr`) 공지사항 게시판(`menuNo=66`)을 크롤링해서 Notion `FSEC 공지사항 DB`에 신규 글을 push하고, 기존 글의 변경(조회수 등)을 patch한다.

기존 `../fss_monitor/`(금감원 보도자료 → Notion) 파이프라인을 참고해 만들었으며, 아키텍처는 동일하되 크롤 방식이 다르다.

## 크롤 방식

fsec.or.kr는 SPA라 목록이 JS로 렌더링되지만, 내부 JSON API를 그대로 호출할 수 있다:

```
POST https://www.fsec.or.kr/bbs/list
Content-Type: application/json; charset=UTF-8

{
  "menuNo": "66",
  "pagingSearchDto": {
    "page": "1",
    "pageSize": "10",
    "searchContents": "",
    "searchType": "TITLE"
  }
}
```

응답 `resultData[]` 각 원소의 주요 필드:

| 응답 필드 | 매핑 |
|---|---|
| `bbsNo` | 중복 방지 키 (fss의 `nttId` 대체) |
| `title` | 제목 |
| `regUser` | 담당부서 |
| `regDate` | 등록일 (YYYY-MM-DD) |
| `hit` | 조회수 |
| `contents` | HTML 본문 (현재는 미사용, 추후 요약용으로 확장 가능) |

상세 페이지 URL: `https://www.fsec.or.kr/bbs/detail?menuNo=66&bbsNo={bbsNo}`

## 실행 방식
- **GitHub Actions cron** — 매 4시간마다 자동 실행 (KST 07:30 / 11:30 / 15:30 / 19:30 / 23:30 / 03:30) — [`.github/workflows/crawl.yml`](.github/workflows/crawl.yml)
- **수동 실행** — Actions 탭에서 `Run workflow` (workflow_dispatch)
- **로컬 테스트** — 환경변수 세팅 후 `python run_headless.py`

## 파일 구성
| 파일 | 역할 |
|---|---|
| `config.py` | 게시판 API URL, HTTP 헤더, Notion property 매핑, NEW 배지 기간 |
| `crawler.py` | `POST /bbs/list` JSON API 호출 |
| `sync_notion.py` | Notion API wrapper — 스냅샷 로드, diff, create/update |
| `run_headless.py` | 진입점 — 3-way 분기 (신규 create / 변경 update / 오래된 신규 해제) |
| `.github/workflows/crawl.yml` | Actions 워크플로 (4h cron + workflow_dispatch) |

## 동작 요약

매 실행마다:

1. **스냅샷 로드** — Notion DB 전 페이지의 bbsNo/title/조회수/등록일/신규/최초수집 을 in-memory로 읽음
   - **bbsNo backfill** — 페이지의 bbsNo 컬럼이 비어있으면 `원문 링크`에서 `bbsNo=…` 를 파싱해 즉시 채움 (기존 수동 페이지 호환)
2. **크롤** — fsec 상위 `PAGES_TO_FETCH`(=2) 페이지 파싱
3. **3-way 분기**:
   | 케이스 | 판정 | 조치 |
   |---|---|---|
   | 신규 | 크롤에서 나온 bbsNo가 스냅샷에 없음 | `pages.create` + `신규=true` + `최초수집=now` |
   | 업데이트 | 스냅샷에 있으나 조회수/제목/부서/등록일/신규창구 중 하나라도 변경 | `pages.update` 로 변경 필드만 patch |
   | 오래된 신규 해제 | 이번 크롤에 안 잡힌 페이지 중 `신규=true`이고 `first_seen + 24h < now` | `신규=false` |
4. **신규 push 시 mention 코멘트** — `NOTION_MENTION_USER_ID` 설정 시, 각 신규 페이지에 자동 코멘트 작성:
   `@Kiwoom {제목} | {담당부서} | 새글 업데이트 확인 필요`
5. **Summary page 갱신** — `NOTION_SUMMARY_PAGE_ID` 설정 & 변경 발생 시, 요약 페이지의 sentinel 사이 블록을 최신 통계로 교체
6. 로그에 `추가 N · 업데이트 M · 신규해제 K · 멘션 X · 실패 F · Notion 누적 T건` 요약

## Notion DB 스키마

`Crawler_FSEC > FSEC 공지사항 DB` (수동으로 생성 필요)

| 컬럼 | 타입 | 내용 |
|---|---|---|
| 제목 | Title | 게시글 제목 |
| 등록일 | Date | fsec 등록일 |
| 담당부서 | Text | 담당부서 (regUser) |
| 조회수 | Number | 조회수 (매 sync 시 갱신) |
| 원문 링크 | URL | fsec 상세 페이지 URL |
| 신규 | Checkbox | 최초 수집 이후 24시간 이내면 true |
| 최초 수집 | Date | 크롤러가 처음 발견한 시각 (KST) |
| bbsNo | Rich text | 중복 방지 키 (fsec 게시글 고유 ID) |

## GitHub Secrets

| Name | 필수 | Value |
|---|---|---|
| `NOTION_TOKEN` | ✅ | Notion Integration secret (`ntn_...`) |
| `NOTION_DB_ID` | ✅ | `FSEC 공지사항 DB`의 database ID |
| `NOTION_SUMMARY_PAGE_ID` | ⏸ 선택 | 요약 페이지 ID — 설정 시 매 sync에서 요약 통계 자동 갱신 |
| `NOTION_MENTION_USER_ID` | ⏸ 선택 | Notion 사용자 UUID (CSV 지원) — 설정 시 신규 push된 페이지마다 `@mention` 코멘트 자동 작성 |

> Integration이 대상 DB **그리고** 요약 페이지에 각각 연결되어 있어야 한다: 각 페이지 → `···` → `Connections` → Integration 추가.

## 로컬 테스트

크롤러 단독:
```powershell
cd fsec_monitor
pip install -r requirements.txt
python crawler.py
```

Notion sync 전체:
```powershell
$env:NOTION_TOKEN = "ntn_..."
$env:NOTION_DB_ID = "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
$env:NOTION_SUMMARY_PAGE_ID = "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"   # optional
python run_headless.py
```

## 조정 파라미터 (`config.py`)
- `PAGES_TO_FETCH` — 크롤할 목록 페이지 수 (기본 2)
- `PAGE_SIZE` — 페이지당 게시글 수 (기본 10)
- `NEW_BADGE_HOURS` — 신규 체크 유지 시간 (기본 24)
- `NOTION_RATE_DELAY` — Notion API 호출 간격 초 (기본 0.35)
- `NOTION_PROPS` — 실제 DB 컬럼명과의 매핑
