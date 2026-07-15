"""금융보안원(fsec.or.kr) 공지사항 게시판 크롤러.

내부 JSON API `POST /bbs/list` 를 직접 호출해 목록을 가져온다.
"""
import requests

from config import (
    BOARD_LIST_URL,
    DETAIL_URL_TEMPLATE,
    HTTP_HEADERS,
    HTTP_TIMEOUT,
    MENU_NO,
    PAGE_SIZE,
    PAGES_TO_FETCH,
)


def _normalize(item: dict) -> dict:
    bbs_no = item.get("bbsNo")
    if bbs_no is None:
        return None
    bbs_no = str(bbs_no)
    return {
        "bbs_no": bbs_no,
        "title": (item.get("title") or "").strip(),
        "department": (item.get("regUser") or "").strip(),
        "posted_date": (item.get("regDate") or "").strip(),
        "view_count": item.get("hit"),
        "link": DETAIL_URL_TEMPLATE.format(menu_no=MENU_NO, bbs_no=bbs_no),
    }


def fetch_page(page_index: int = 1) -> list[dict]:
    payload = {
        "menuNo": MENU_NO,
        "pagingSearchDto": {
            "page": str(page_index),
            "pageSize": str(PAGE_SIZE),
            "searchContents": "",
            "searchType": "TITLE",
        },
    }
    resp = requests.post(
        BOARD_LIST_URL,
        headers=HTTP_HEADERS,
        json=payload,
        timeout=HTTP_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    if data.get("resultCode") != "00":
        raise RuntimeError(f"fsec API error: {data.get('resultCode')} {data.get('resultMsg')}")
    rows = []
    for item in data.get("resultData") or []:
        row = _normalize(item)
        if row:
            rows.append(row)
    return rows


def fetch_all(pages: int = PAGES_TO_FETCH) -> list[dict]:
    seen: dict[str, dict] = {}
    for p in range(1, pages + 1):
        for row in fetch_page(p):
            seen.setdefault(row["bbs_no"], row)
    return list(seen.values())


if __name__ == "__main__":
    posts = fetch_all()
    print(f"Fetched {len(posts)} posts")
    for p in posts[:5]:
        print(
            f"  [{p['bbs_no']}] {p['posted_date']} | hit={p['view_count']} "
            f"| {p['department']} | {p['title'][:50]}"
        )
