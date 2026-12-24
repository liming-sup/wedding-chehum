"""웨딩 체험단 모으기 → data.json
사이트별로 웨딩 키워드 검색 결과를 읽어 지금 신청 가능한 공고만 모은다.
- API가 있는 곳: 리뷰노트, 체험뷰
- 화면을 그려서 읽는 곳: Playwright로 검색 결과의 공고 카드 글자를 읽음
매일 GitHub Actions에서 실행(한국 시간 아침 8시 전후)."""
import json, os, re, sys, time, datetime, urllib.request, urllib.parse, ssl, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.date()
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
Q = lambda s: urllib.parse.quote(s)

# 검색어(사이트 검색창에 넣는 말)
QUERIES = ['웨딩', '웨딩홀', '스드메', '드레스', '스냅', '웨딩촬영', '본식', '예복', '한복', '청첩장', '부케',
           '웨딩밴드', '커플링', '답례품', '이바지', '신부관리', '웨딩관리', '헤어변형', '식전영상', '프로포즈']

# 분류(위에서부터 먼저 걸리는 것)
CATS = [
    ('hall', '웨딩홀 투어·시식', r'웨딩홀|예식장|컨벤션|하우스웨딩|채플|웨딩\s*시식|호텔\s*웨딩|웨딩\s*투어'),
    ('film', '식전영상', r'식전\s*영상|성장\s*영상|모바일\s*청첩장\s*영상|웨딩\s*영상'),
    ('ring', '웨딩밴드·커플링', r'웨딩\s*밴드|커플링|예물|반지|다이아'),
    ('studio', '스튜디오·스냅·DVD', r'스튜디오|스냅|웨딩\s*촬영|본식\s*촬영|DVD|사진관|포토|프로필\s*촬영|리허설'),
    ('dress', '예복·드레스·한복', r'드레스|예복|턱시도|한복|정장|테일러|수트|슈트|브라이드|웨딩\s*슈즈|혼주'),
    ('gift', '답례품·이바지', r'답례품|이바지|폐백|떡|답례'),
    ('care', '신부관리·헤어메이크업', r'신부\s*관리|웨딩\s*관리|피부|에스테틱|경락|윤곽|작은\s*얼굴|얼굴\s*관리|스킨|왁싱|두피|메이크업|헤어\s*변형|속눈썹|네일|다이어트|체형'),
    ('etc', '청첩장·부케·기타', r'청첩장|부케|프로포즈|프러포즈|상견례|웨딩|신부|신랑|예비부부|결혼'),
]
STRONG = re.compile(r'웨딩|신부|신랑|예비부부|결혼|본식|스드메|드레스|예복|턱시도|한복|청첩장|부케|답례품|이바지|폐백|커플링|예물|스냅|스튜디오|혼주|프로포즈|프러포즈|상견례|식전\s*영상|브라이드|브라이달|예식')
CARE = re.compile(r'신부\s*관리|웨딩\s*관리|피부\s*관리|에스테틱|경락|윤곽|작은\s*얼굴|브라이달|헤어\s*메이크업|헤어\s*변형|혼주\s*메이크업')
EXCLUDE = re.compile(r'반려|강아지|애견|펫|키즈|아기|유아|어린이|돌\s*스냅|돌답례|돌\s*답례|만삭|가족사진|증명사진|바디프로필|성인|태교|육아|백일|돌잔치|산후|임산부|생일|조문|장례|우정링|데일리링|간호사|직장퇴사|졸업|입학')


def cat_of(text):
    for k, _, rx in CATS:
        if re.search(rx, text): return k
    return 'etc'


def keep(text):
    if EXCLUDE.search(text) and not re.search(r'웨딩|신부|결혼|본식|예식', text): return False
    return bool(STRONG.search(text) or CARE.search(text))


def get(url, as_json=False, timeout=25):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ko-KR,ko;q=0.9'})
    ctx = ssl.create_default_context()
    try:
        import certifi; ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception: pass
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        b = r.read().decode('utf-8', 'ignore')
    return json.loads(b) if as_json else b


REGION_RX = re.compile(r'^\s*\[([^\]]{1,20})\]')
SIDO = ['서울', '경기', '인천', '부산', '대구', '광주', '대전', '울산', '세종', '강원', '충북', '충남', '전북', '전남', '경북', '경남', '제주']
SIDO_ALIAS = {'충청북도': '충북', '충청남도': '충남', '전라북도': '전북', '전북특별자치도': '전북', '전라남도': '전남', '경상북도': '경북', '경상남도': '경남',
              '강원특별자치도': '강원', '제주특별자치도': '제주', '서울특별시': '서울', '경기도': '경기', '인천광역시': '인천', '부산광역시': '부산',
              '대구광역시': '대구', '광주광역시': '광주', '대전광역시': '대전', '울산광역시': '울산', '세종특별자치시': '세종',
              '분당': '경기', '판교': '경기', '수원': '경기', '성남': '경기', '일산': '경기', '고양': '경기', '용인': '경기', '부천': '경기', '안양': '경기',
              '홍대': '서울', '강남': '서울', '청담': '서울', '압구정': '서울', '신사': '서울', '잠실': '서울', '명동': '서울', '종로': '서울', '성수': '서울',
              '해운대': '부산', '서면': '부산', '센텀': '부산', '전주': '전북', '천안': '충남', '청주': '충북', '창원': '경남', '김해': '경남', '포항': '경북', '경주': '경북',
              '마포': '서울', '송파': '서울', '강동': '서울', '서초': '서울', '영등포': '서울', '용산': '서울', '동작': '서울', '관악': '서울', '노원': '서울', '은평': '서울', '강서구': '서울', '구로': '서울', '충정로': '서울', '합정': '서울', '건대': '서울', '천호': '서울', '둔촌': '서울', '선릉': '서울', '역삼': '서울', '논현': '서울', '신촌': '서울', '이태원': '서울', '한남': '서울', '여의도': '서울', '목동': '서울', '마곡': '서울', '왕십리': '서울', '성신여대': '서울',
              '남양주': '경기', '하남': '경기', '김포': '경기', '파주': '경기', '화성': '경기', '동탄': '경기', '평택': '경기', '광명': '경기', '의정부': '경기', '시흥': '경기', '안산': '경기', '구리': '경기', '오산': '경기', '광교': '경기', '군포': '경기', '의왕': '경기', '과천': '경기', '이천': '경기', '안성': '경기', '양주': '경기', '포천': '경기', '광주시': '경기', '위례': '경기', '다산': '경기',
              '구미': '경북', '안동': '경북', '진주': '경남', '양산': '경남', '거제': '경남', '통영': '경남', '익산': '전북', '군산': '전북', '아산': '충남', '서산': '충남', '논산': '충남', '세종시': '세종', '충주': '충북', '제천': '충북', '광양': '전남', '속초': '강원', '동해': '강원', '기장': '부산', '하단': '부산', '사하': '부산', '수성': '대구', '달서': '대구', '동성로': '대구', '둔산': '대전', '유성': '대전', '부평': '인천', '미추홀': '인천', '청라': '인천',
              '목포': '전남', '여수': '전남', '순천': '전남', '춘천': '강원', '원주': '강원', '강릉': '강원', '송도': '인천', '검단': '인천'}


def region_of(text, hint=''):
    m = REGION_RX.search(text)
    if m:
        b = m.group(1)
        for k, v in SIDO_ALIAS.items():
            if k in b: return v
        for k in SIDO:
            if k in b: return k
    s = (hint or '') + ' ' + text
    if re.search(r'배송|재택|전국|구매평|기자단', s) and not REGION_RX.search(text): return '전국·배송'
    for k, v in SIDO_ALIAS.items():
        if k in s: return v
    for k in SIDO:
        if k in s: return k
    return ''


def deadline_from_text(t):
    t = t.replace('\u00a0', ' ')
    m = re.search(r'D\s*-\s*day\b(?!\s*\d)|D\s*-\s*DAY\b(?!\s*\d)|오늘\s*마감', t, re.I)
    if m: return TODAY
    m = re.search(r'D\s*-\s*(?:day|Day|DAY)?\s*(\d{1,3})\b', t)
    if m: return TODAY + datetime.timedelta(days=int(m.group(1)))
    m = re.search(r'(\d{1,3})\s*일\s*남', t)
    if m: return TODAY + datetime.timedelta(days=int(m.group(1)))
    m = re.search(r'~\s*(\d{4}[./-])?(\d{1,2})[./-](\d{1,2})', t)
    if m:
        mo, d = int(m.group(2)), int(m.group(3))
        y = int(m.group(1)[:4]) if m.group(1) else TODAY.year
        try:
            dt = datetime.date(y, mo, d)
            if not m.group(1) and dt < TODAY - datetime.timedelta(days=30): dt = datetime.date(y + 1, mo, d)
            return dt
        except ValueError: pass
    return None


def counts_from_text(t):
    m = re.search(r'신청\s*(\d[\d,]*)\s*명?\s*[/|]\s*(?:모집\s*)?(\d[\d,]*)', t) or re.search(r'(\d[\d,]*)\s*명\s*신청\s*[|/]\s*(\d[\d,]*)\s*명\s*모집', t)
    if m: return int(m.group(1).replace(',', '')), int(m.group(2).replace(',', ''))
    m = re.search(r'모집\s*인원\s*:?\s*\D{0,6}(\d+)', t); a = re.search(r'현재\s*(\d+)\s*[팀명]\s*신청', t)
    if m or a: return (int(a.group(1)) if a else None), (int(m.group(1)) if m else None)
    return None, None


def type_from_text(t):
    if re.search(r'기자단', t): return '기자단'
    if re.search(r'배송|구매평|페이백|재택', t): return '배송'
    if re.search(r'방문', t): return '방문'
    return ''


def channel_from_text(t):
    if re.search(r'릴스|reels', t, re.I): return '릴스'
    if re.search(r'인스타|instagram', t, re.I): return '인스타'
    if re.search(r'유튜브|쇼츠', t): return '유튜브'
    return '블로그'


CLOSED = re.compile(r'모집\s*마감|마감\s*완료|신청\s*마감|모집\s*종료|(?<![가-힣])종료(?![가-힣])|마감되었|발표\s*완료|선정\s*완료')
BADGE = re.compile(r'^(방문형|배송형|기자단|구매평|실시간|우리동네|확률UP|셀러커넥트|최신 체험|NEW|BEST)?$')


def fix_title(title, text):
    if title and not BADGE.match(title) and '검색결과' not in title and len(title) >= 3: return title
    m = re.search(r'\[[^\]]{1,25}\][^\[]{2,70}?(?=\s(?:D\s*-|신청|상시|모집|P \d|\d+일 남|\(~)|$)', text)
    if m: return m.group(0).strip()
    return TITLE_CLEAN.sub('', re.split(r'D\s*-|신청|\d+일 남음|모집|상시', text)[0]).strip()[:80]


TITLE_CLEAN = re.compile(r'^(방문형|배송형|기자단|구매평|MD추천|주말|NEW|BEST|HOT|프리미엄|Blog|블로그|인스타|릴스|리뷰|최신 체험|\s|·)+')


def item(site, url, title, text='', **kw):
    title = re.sub(r'\s+', ' ', title).strip()
    full = f'{title} {text}'
    dl = kw.pop('deadline', None) or deadline_from_text(text)
    ap, rc = kw.pop('apply', None), kw.pop('recruit', None)
    if ap is None and rc is None: ap, rc = counts_from_text(text)
    tp = kw.pop('type', None) or type_from_text(full)
    rg = kw.pop('region', None) or region_of(title, text)
    if not rg and tp in ('배송', '기자단'): rg = '전국·배송'
    return dict(site=site, url=url, title=title, region=rg,
                deadline=dl.isoformat() if dl else None, apply=ap, recruit=rc,
                type=tp, channel=kw.pop('channel', None) or channel_from_text(full),
                cat=cat_of(title) if cat_of(title) != 'etc' else cat_of(full), text=text[:200])


# ── API 사이트 ─────────────────────────────
def reviewnote(q):
    out = []
    for page in range(0, 4):
        d = get(f'https://www.reviewnote.co.kr/api/v2/campaigns?gugunSelected=&search={Q(q)}&coord=&limit=16&page={page}', True)
        for x in d.get('objects', []):
            if x.get('status') not in (None, 'SELECT', 'RECRUIT', 'OPEN') and x.get('status') != 'SELECT': pass
            dl = None
            if x.get('applyEndAt'):
                dl = datetime.datetime.fromisoformat(x['applyEndAt'].replace('Z', '+00:00')).astimezone(KST).date()
            sort = {'VISIT': '방문', 'DELIVERY': '배송', 'PRESS': '기자단'}.get(x.get('sort'), '')
            ch = {'BLOG': '블로그', 'INSTAGRAM': '인스타', 'REELS': '릴스', 'YOUTUBE': '유튜브'}.get(x.get('channel'), '블로그')
            out.append(item('리뷰노트', f'https://www.reviewnote.co.kr/campaigns/{x["id"]}', x['title'], x.get('offer') or '',
                            deadline=dl, apply=x.get('applicantCount'), recruit=x.get('infNum'), type=sort, channel=ch,
                            region=region_of(x['title'], (x.get('sido') or {}).get('name', '') + ' ' + (x.get('city') or ''))))
        if not d.get('has_more'): break
    return out


def chvu(q):
    d = get(f'https://chvu.co.kr/v2/campaigns?category=search&searchQuery={Q(q)}&sort=-created&page=1&count=100', True)
    out = []
    for x in d.get('data', []):
        dl = datetime.datetime.fromtimestamp(x['closeAt'] / 1000, KST).date() if x.get('closeAt') else None
        rg = x.get('region') or {}
        out.append(item('체험뷰', f'https://chvu.co.kr/campaign/{x["campaignId"]}', x['title'], x.get('subtitle') or '',
                        deadline=dl, apply=x.get('currentApplicants'), recruit=x.get('reviewerLimit'),
                        type={'visit': '방문', 'delivery': '배송', 'press': '기자단'}.get(x.get('activity'), ''),
                        channel={'blog': '블로그', 'instagram': '인스타', 'reels': '릴스', 'youtube': '유튜브'}.get(x.get('channel'), '블로그'),
                        region=region_of(x['title'], f"{rg.get('sido', '')} {rg.get('sigungu', '')}")))
    return out


import html as _html


def seg_cards(h, link_rx, base):
    """HTML을 공고 링크 위치로 잘라 카드별 글자를 만든다(서버에서 그려 주는 목록용)."""
    body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>', ' ', h)
    ms = list(re.finditer(link_rx, body))
    out, seen = [], set()
    for i, m in enumerate(ms):
        u = base + m.group(1) if not m.group(1).startswith('http') else m.group(1)
        if u in seen: continue
        end = ms[i + 1].start() if i + 1 < len(ms) else m.end() + 3000
        while i + 1 < len(ms) and ms[i + 1].group(1) == m.group(1) and end < m.end() + 3000:
            i += 1; end = ms[i + 1].start() if i + 1 < len(ms) else m.end() + 3000
        t = _html.unescape(re.sub(r'<[^>]+>', ' ', body[m.start():end]))
        t = re.sub(r'\s+', ' ', t.replace('-->', ' ')).strip()
        seen.add(u); out.append((u, t))
    return out


def modublog():
    """HTTP로 열면 자바스크립트 확인 화면이 나와서(해외 서버) 크롬으로 연다."""
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as p:
        kw = {'channel': 'chrome'} if os.environ.get('USE_CHROME') else {}
        b = p.chromium.launch(**kw)
        ctx = b.new_context(user_agent=UA, locale='ko-KR')
        ctx.route('**/*', lambda r: r.abort() if r.request.resource_type in ('image', 'media', 'font') else r.continue_())
        pg = ctx.new_page()
        for page in range(1, 40):
            pg.goto(f'https://www.modublog.co.kr/bbs/board.php?bo_table=product&page={page}', wait_until='domcontentloaded', timeout=45000)
            try: pg.wait_for_selector('a[href*="/product/"]', timeout=15000)
            except Exception: pass
            cards = seg_cards(pg.content(), r'href="(https://www\.modublog\.co\.kr/product/\d+)(?:\?[^"]*)?"', '')
            if not cards: break
            for u, t in cards:
                if CLOSED.search(t): continue
                title = fix_title('', t)
                if '바로체험' in t and not deadline_from_text(t): t += ' 상시'
                out.append(item('모두블로그', u, title, t))
        b.close()
    return out


# ── 화면을 그려서 읽는 사이트 ─────────────────
# (이름, 검색 주소, 공고 링크에 들어가는 글자)
RENDER = [
    ('서울오빠', 'https://www.seoulouba.co.kr/campaign/?q={q}', '/campaign/?c='),
    ('강남맛집', 'https://xn--939au0g4vj8sq.net/cp/?stx={q}', '/cp/?id='),
    ('리뷰웨이브', 'https://www.reviewwave.kr/search.php?keyword={q}', 'cp_id='),
    ('클립뷰', 'https://xn--5y2bw0fi0u.kr/search.php?keyword={q}', 'cp_id='),
    ('포블로그', 'https://4blog.net/?search={q}', '/campaign/'),
    ('시원뷰', 'https://sioneview.com/?pn=product.search.list&keyword={q}', 'pcode='),
    ('enjoeat', 'https://enjoeat.com/?q={q}', '/campaign/c/'),
]
CARD_JS = '''(pat)=>{const out=[];const seen=new Set();
for(const a of document.querySelectorAll('a[href]')){const h=a.href;if(!h.includes(pat)||seen.has(h))continue;
let c=a;for(let i=0;i<6&&c.parentElement;i++){const p=c.parentElement;if(p.querySelectorAll('a[href*="'+pat+'"]').length>1&&new Set([...p.querySelectorAll('a[href*="'+pat+'"]')].map(x=>x.href)).size>1)break;c=p}
const t=(c.innerText||'').replace(/\\s+/g,' ').trim();if(t.length<4)continue;seen.add(h);
let title=(a.getAttribute('title')||'');const hs=c.querySelector('strong,h3,h4,h5,.title,.tit,[class*=title],[class*=Title],[class*=subject],[class*=name]');
if(!title&&hs)title=hs.innerText;out.push([h,title.replace(/\\s+/g,' ').trim(),t])}return out}'''


def render_worker(jobs):
    from playwright.sync_api import sync_playwright
    res, errs = [], []
    with sync_playwright() as p:
        kw = {'channel': 'chrome'} if os.environ.get('USE_CHROME') else {}
        b = p.chromium.launch(**kw)
        ctx = b.new_context(user_agent=UA, locale='ko-KR', viewport={'width': 1280, 'height': 2000})
        ctx.route('**/*', lambda r: r.abort() if r.request.resource_type in ('image', 'media', 'font') else r.continue_())
        for site, tpl, pat, q in jobs:
            pg = ctx.new_page()
            try:
                pg.goto(tpl.format(q=Q(q)), wait_until='domcontentloaded', timeout=45000)
                try: pg.wait_for_load_state('networkidle', timeout=10000)
                except Exception: pass
                for _ in range(3):
                    pg.mouse.wheel(0, 4000); pg.wait_for_timeout(400)
                for h, title, text in pg.evaluate(CARD_JS, pat):
                    if CLOSED.search(text): continue
                    title = fix_title(title, text)
                    if not title: continue
                    res.append(item(site, h, title, text))
            except Exception as e:
                errs.append(f'{site}/{q}: {e.__class__.__name__}')
            finally:
                pg.close()
        b.close()
    return res, errs


def render_all(jobs, n=6):
    buckets = [jobs[i::n] for i in range(n)]
    res, errs = [], []
    with cf.ThreadPoolExecutor(n) as ex:
        for r, e in ex.map(render_worker, buckets):
            res += r; errs += e
    return res, errs


def main():
    t0 = time.time()
    items, errs, stat = [], [], {}
    for fn, name in [(reviewnote, '리뷰노트'), (chvu, '체험뷰')]:
        for q in QUERIES:
            try: items += fn(q)
            except Exception as e: errs.append(f'{name}/{q}: {e.__class__.__name__}')
    # 해외 접속을 막는 사이트(2026-12-24 GitHub 서버에서 확인): 포블로그=Cloudflare 봇 확인, 시원뷰=국가 차단, 강남맛집=응답 없음
    abroad_blocked = {'포블로그', '시원뷰', '강남맛집'} if os.environ.get('GITHUB_ACTIONS') else set()
    jobs = [(s, tpl, pat, q) for s, tpl, pat in RENDER for q in QUERIES if s not in abroad_blocked]
    with cf.ThreadPoolExecutor(1) as ex:
        fut = ex.submit(modublog)
        r, e = render_all(jobs); items += r; errs += e
        try: items += fut.result()
        except Exception as e: errs.append(f'모두블로그: {e.__class__.__name__}')

    # 정리: 중복 제거, 웨딩 관련만, 마감 안 지난 것만
    prev = {}
    try:
        for x in json.load(open(os.path.join(ROOT, 'data.json')))['items']: prev[x['url']] = x.get('first_seen')
    except Exception: pass
    items.sort(key=lambda x: x['site'] == 'enjoeat')  # 모아보기 사이트는 원래 사이트보다 뒤로(중복 시 원래 사이트 남김)
    seen, out = set(), []
    for x in items:
        u = x['url'].split('#')[0]
        if u in seen: continue
        if not keep(f"{x['title']} {x['text']}"): continue
        if re.search(r'로그인|회원가입|고객센터|검색결과', x['title']) or len(x['title']) < 3: continue
        if x['type'] == '배송' and not re.search(r'웨딩|결혼|신부|신랑|브라이덜|브라이달|혼주|예비부부|청첩장|부케|이바지|폐백|예식', x['title']): continue
        key = re.sub(r'\[[^\]]*\]|\s|[^가-힣A-Za-z0-9]', '', x['title'])[:20] + (x['deadline'] or '')
        if key in seen: continue
        seen.add(key)
        if x['deadline'] and x['deadline'] < TODAY.isoformat(): continue
        seen.add(u); x['url'] = u
        x['first_seen'] = prev.get(u) or TODAY.isoformat()
        x.pop('text', None)
        out.append(x)
        stat[x['site']] = stat.get(x['site'], 0) + 1
    out.sort(key=lambda x: (x['deadline'] or '9999', x['title']))
    data = dict(updated=NOW.strftime('%Y-%m-%d %H:%M'), date=TODAY.isoformat(), count=len(out), sites=stat,
                errors=errs[:50], seconds=round(time.time() - t0), items=out)
    json.dump(data, open(os.path.join(ROOT, 'data.json'), 'w'), ensure_ascii=False, indent=0)
    print('총', len(out), '건', stat, '오류', len(errs), f'{data["seconds"]}초')


if __name__ == '__main__':
    main()
