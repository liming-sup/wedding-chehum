# 리밍표 웨딩 체험단 (wedding-chehum)

여러 체험단 사이트의 웨딩 관련 공고를 매일 모아 보여 주는 공개 페이지. 뮤즈(muse.ai)로 만든 버전이 48시간마다 링크가 바뀌고 자동 업데이트가 안 돼서 2026-12-23 옮겨 만들었다.

- 주소(고정): https://liming-sup.github.io/wedding-chehum/
- 저장소: liming-sup/wedding-chehum (public, GitHub Pages main 루트)
- 화면: `index.html` 한 파일. `data.json`을 불러와 그림. 찜·신청 표시는 방문자 브라우저(localStorage)에만 저장.
- 수집: `scraper/collect.py` → `data.json`. GitHub Actions `.github/workflows/update.yml`이 매일 22:40 UTC(한국 07:40)에 돌리고 바뀌면 커밋.
  - API: 리뷰노트(`/api/v2/campaigns?search=`), 체험뷰(`/v2/campaigns?searchQuery=`)
  - 목록 넘기기(크롬): 모두블로그(전체 목록을 넘기며 웨딩만)
  - 브라우저로 그려서 읽음(Playwright): 서울오빠, 강남맛집, 리뷰웨이브, 클립뷰, 시원뷰, 포블로그, enjoeat(모아보기 사이트, 중복이면 원래 사이트 우선)
  - 웨딩 판단: `STRONG`(웨딩 단어) 또는 `CARE`(신부관리·피부관리 등) 정규식. 분류는 `CATS`.
  - 마감 지난 것, `CLOSED`(모집마감·종료) 글자가 있는 카드는 뺀다. 처음 본 날(`first_seen`)이 오늘이면 NEW.
- 로컬 시험: `USE_CHROME=1 ~/.local/share/second-brain/venv/bin/python scraper/collect.py` (번들 chromium이 없어 시스템 크롬 사용)
- 안 되는 사이트(2026-12-23 확인): 레뷰·미블(검색에 로그인 필요), 디너의여왕(검색 결과가 안 나옴), 오마이블로그·클라우드리뷰·아싸뷰·메타체험단·스폰·포포몬·체험인·레민(검색 결과를 못 읽음), 놀러와체험단(카드가 한 덩어리로 읽힘).
- GitHub 서버(미국)에서 막히는 곳(2026-12-24 확인): 포블로그(Cloudflare 봇 확인), 시원뷰(국가 차단), 강남맛집(응답 없음) → Actions에서는 건너뜀(`GITHUB_ACTIONS`). 모두블로그는 HTTP로 열면 JS 확인 화면이 나와서 크롬으로 연다.
- 커밋: `git -c user.name="liming-sup" -c user.email="liming-sup@users.noreply.github.com"`.
