"""fsec monitor 페이지 안의 DB ID 를 자동으로 찾아서 출력한다.

GitHub Secrets 의 NOTION_DB_ID 를 잘못 등록했을 때 정확한 값을 재확인용.

실행:
    $env:NOTION_TOKEN = "ntn_..."
    python find_db_id.py
"""
import os
import sys

from notion_client import Client

PARENT_PAGE_ID = "39e0f4111b5380fd8002fe5dfeb58a14"  # fsec monitor 페이지


def main() -> int:
    token = (os.environ.get("NOTION_TOKEN") or "").strip()
    if not token:
        print("NOTION_TOKEN 미설정")
        return 1

    notion = Client(auth=token)
    children = notion.blocks.children.list(block_id=PARENT_PAGE_ID)
    dbs = []
    for block in children.get("results", []):
        if block.get("type") == "child_database":
            dbs.append({
                "id": block["id"],
                "title": block.get("child_database", {}).get("title", ""),
            })

    if not dbs:
        print("child_database 없음. Integration 연결 상태 확인 필요.")
        return 2

    print(f"fsec monitor 페이지 안의 DB {len(dbs)}개:\n")
    for db in dbs:
        # 하이픈 없는 32자 UUID 로 출력 (Secrets 붙여넣기 편의)
        raw = db["id"].replace("-", "")
        print(f"  title  = {db['title']}")
        print(f"  id     = {db['id']}")
        print(f"  raw    = {raw}   ← GitHub Secret 에 이 값으로 등록")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
