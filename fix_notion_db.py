"""기존 DB 의 컬럼을 config.NOTION_PROPS 스키마에 맞춰 추가/rename 한다.

Notion API 2025-09-03: databases.create 는 이제 컨테이너만 만들고
컬럼은 data_sources.update 로 추가해야 함. setup_notion_db.py 가
과거 API 스타일로 호출해서 빈 DB 가 생긴 경우를 이 스크립트가 복구.

실행:
    $env:NOTION_TOKEN = "ntn_..."
    $env:NOTION_DB_ID = "..."
    python fix_notion_db.py
"""
import os
import sys

from notion_client import Client

TARGET_SCHEMA = {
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
    db_id = (os.environ.get("NOTION_DB_ID") or "").strip()
    if not token or not db_id:
        print("NOTION_TOKEN, NOTION_DB_ID 환경변수 필요.")
        return 1

    notion = Client(auth=token)

    db = notion.databases.retrieve(database_id=db_id)
    ds_list = db.get("data_sources") or []
    if not ds_list:
        print("data_source 없음. DB 상태 이상.")
        return 2
    ds_id = ds_list[0]["id"]
    print(f"data_source_id = {ds_id}")

    ds = notion.data_sources.retrieve(data_source_id=ds_id)
    current = ds.get("properties", {})
    print(f"\n현재 컬럼 ({len(current)}개):")
    for name, prop in current.items():
        print(f"  - {name}: {prop.get('type')}")

    # 현재 title 컬럼 찾기 (Notion 기본은 "Name")
    current_title_name = None
    for name, prop in current.items():
        if prop.get("type") == "title":
            current_title_name = name
            break

    updates: dict = {}

    # 1) 기본 title 컬럼을 "제목"으로 rename
    if current_title_name and current_title_name != "제목":
        updates[current_title_name] = {"name": "제목"}
        print(f"\n→ rename: '{current_title_name}' → '제목'")

    # 2) 없는 컬럼 추가
    for name, spec in TARGET_SCHEMA.items():
        if "title" in spec:
            continue  # title 은 위에서 처리
        if name not in current:
            updates[name] = spec
            print(f"→ add:    '{name}' ({list(spec.keys())[0]})")

    if not updates:
        print("\n✅ 스키마 이미 일치. 수정 불필요.")
        return 0

    print(f"\n→ 적용 중... ({len(updates)}건)")
    notion.data_sources.update(data_source_id=ds_id, properties=updates)
    print("✅ 완료. 이제 다시 실행:")
    print("   python run_headless.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
