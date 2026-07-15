"""Notion DB 의 최신 페이지에 [테스트] mention 코멘트를 붙인다.

알림이 실제로 사용자에게 도착하는지 검증용. run_headless.py 는
posted_date + 24h 필터가 있어서 오래된 글엔 mention 안 감 → 이 스크립트로
필터 무관하게 강제 mention.

실행:
    $env:NOTION_TOKEN = "ntn_..."
    $env:NOTION_DB_ID = "..."
    $env:NOTION_MENTION_USER_ID = "uuid1,uuid2"   # CSV 지원
    python test_mention.py
"""
import os
import sys

from notion_client import Client

from config import NOTION_PROPS
from sync_notion import _post_new_page_mention, _read_rich_text, _read_title, get_data_source_id


def _parse_csv(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


def main() -> int:
    token = (os.environ.get("NOTION_TOKEN") or "").strip()
    db_id = (os.environ.get("NOTION_DB_ID") or "").strip()
    user_ids = _parse_csv(os.environ.get("NOTION_MENTION_USER_ID"))

    if not token or not db_id:
        print("NOTION_TOKEN, NOTION_DB_ID 환경변수 필요.")
        return 1
    if not user_ids:
        print("NOTION_MENTION_USER_ID 환경변수 필요 (mention 대상 UUID).")
        return 1

    notion = Client(auth=token)
    ds_id = get_data_source_id(notion, db_id)

    p = NOTION_PROPS
    # 등록일 desc 로 최신 1건
    resp = notion.data_sources.query(
        data_source_id=ds_id,
        page_size=1,
        sorts=[{"property": p["posted_date"], "direction": "descending"}],
    )
    results = resp.get("results") or []
    if not results:
        print("DB 에 페이지 없음. run_headless.py 를 먼저 실행해서 sync 완료 후 재시도.")
        return 2

    page = results[0]
    title = _read_title(page["properties"].get(p["title"], {}))
    dept = _read_rich_text(page["properties"].get(p["department"], {}))
    posted = (page["properties"].get(p["posted_date"], {}).get("date") or {}).get("start", "")
    page_id = page["id"]

    print(f"→ 대상 페이지 (최신 등록일 {posted}):")
    print(f"    제목  : {title}")
    print(f"    담당부서: {dept}")
    print(f"    page_id: {page_id}")
    print(f"→ mention 대상 UUID {len(user_ids)}명: {[u[:8]+'…' for u in user_ids]}")
    print()

    try:
        _post_new_page_mention(notion, page_id, user_ids, f"[테스트] {title}", dept)
        print("✅ mention 코멘트 작성 성공")
        print("   → Notion 앱/브라우저에서 알림 아이콘(🔔) 확인.")
        print("   → 이메일 알림은 Notion Settings → Notifications 에 따라 다름.")
        return 0
    except Exception as e:
        print(f"❌ mention 실패: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
