"""fsec monitor 페이지 안에 'FSEC 공지사항 DB' 를 자동 생성한다.

한 번만 실행. 성공 시 데이터베이스 ID를 출력하니, 그 값을
GitHub Secrets 의 NOTION_DB_ID 로 등록하면 된다.

실행:
    $env:NOTION_TOKEN = "ntn_..."
    $env:PARENT_PAGE_ID = "..."  # fsec monitor 페이지 ID (32자 hex)
    python setup_notion_db.py
"""
import os
import sys

from notion_client import Client

DB_TITLE = "FSEC 공지사항 DB"


def build_schema() -> dict:
    """Notion DB 스키마 정의. config.NOTION_PROPS 컬럼명과 정확히 일치."""
    return {
        "제목": {"title": {}},
        "등록일": {"date": {}},
        "담당부서": {"rich_text": {}},
        "조회수": {"number": {"format": "number"}},
        "원문 링크": {"url": {}},
        "신규": {"checkbox": {}},
        "최초 수집": {"date": {}},
        "bbsNo": {"rich_text": {}},
    }


def main() -> int:
    token = (os.environ.get("NOTION_TOKEN") or "").strip()
    parent_page_id = (os.environ.get("PARENT_PAGE_ID") or "").strip()
    if not token:
        print("NOTION_TOKEN 환경변수 미설정. crawler_bot integration secret 을 넣고 다시 실행:")
        print('  $env:NOTION_TOKEN = "ntn_..."')
        return 1
    if not parent_page_id:
        print("PARENT_PAGE_ID 환경변수 미설정. fsec monitor 페이지 ID 를 넣고 다시 실행:")
        print('  $env:PARENT_PAGE_ID = "..."')
        return 1

    notion = Client(auth=token)

    # 이미 있는 DB인지 확인 (재실행 방어)
    children = notion.blocks.children.list(block_id=parent_page_id)
    for block in children.get("results", []):
        if block.get("type") == "child_database":
            existing_title = block.get("child_database", {}).get("title", "")
            if existing_title == DB_TITLE:
                print(f"→ 이미 존재: '{DB_TITLE}'")
                print(f"  database_id = {block['id']}")
                return 0

    print(f"→ '{DB_TITLE}' 생성 중...")
    # Notion API 2025-09-03: properties 는 initial_data_source 안에 들어가야 함.
    # 옛 스타일(properties=...) 로 넘기면 컬럼 없이 빈 DB 만 생성됨.
    db = notion.databases.create(
        parent={"type": "page_id", "page_id": parent_page_id},
        title=[{"type": "text", "text": {"content": DB_TITLE}}],
        initial_data_source={"properties": build_schema()},
    )
    db_id = db["id"]
    print(f"  ✅ 생성 완료")
    print(f"  database_id = {db_id}")
    print()
    print("다음 단계:")
    print(f"  1. GitHub Secrets 등록 — NOTION_DB_ID = {db_id}")
    print(f"  2. (선택) NOTION_SUMMARY_PAGE_ID = {parent_page_id}")
    print(f"  3. 로컬 테스트: $env:NOTION_DB_ID='{db_id}'; python run_headless.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
