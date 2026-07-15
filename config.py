# 금융보안원(fsec.or.kr) 공지사항 게시판 (menuNo=66)
# JSON API 기반 — BeautifulSoup 불필요, requests + JSON POST 만으로 목록 수집.
BOARD_LIST_URL = "https://www.fsec.or.kr/bbs/list"
DETAIL_URL_TEMPLATE = "https://www.fsec.or.kr/bbs/detail?menuNo={menu_no}&bbsNo={bbs_no}"
MENU_NO = "66"

PAGES_TO_FETCH = 2
PAGE_SIZE = 10

HTTP_TIMEOUT = 20
HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://www.fsec.or.kr/bbs/66",
}

# Notion DB property names — 실제 DB 컬럼명과 정확히 일치해야 함.
# (DB: Crawler_FSEC > FSEC 공지사항 DB)
NOTION_PROPS = {
    "title": "제목",           # Title
    "posted_date": "등록일",    # Date
    "department": "담당부서",   # Rich text (regUser)
    "view_count": "조회수",     # Number (hit)
    "link": "원문 링크",        # URL
    "is_new": "신규",           # Checkbox
    "first_seen": "최초 수집",  # Date (datetime)
    "bbs_no": "bbsNo",         # Rich text — 중복 방지 키
}

# "신규" 배지 유지 기간
NEW_BADGE_HOURS = 24

# @mention 코멘트를 붙일 최대 age (posted_date 기준, 시간)
# 첫 실행 시 오래된 20건에 대량 코멘트 발송 방지 · 이후엔 진짜 신규 글에만 알림
MENTION_MAX_AGE_HOURS = 24

# Notion API rate limit 회피용 sleep 간격 (초)
NOTION_RATE_DELAY = 0.35
