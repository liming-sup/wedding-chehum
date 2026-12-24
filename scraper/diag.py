import urllib.request, ssl, re
from playwright.sync_api import sync_playwright
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
U={'modu':'https://www.modublog.co.kr/bbs/board.php?bo_table=product&page=1',
 '4blog':'https://4blog.net/?search=%EC%9B%A8%EB%94%A9',
 'sione':'https://sioneview.com/?pn=product.search.list&keyword=%EC%9B%A8%EB%94%A9',
 'gangnam':'https://xn--939au0g4vj8sq.net/cp/?stx=%EC%9B%A8%EB%94%A9'}
for k,u in U.items():
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=25,context=ssl._create_unverified_context())
        h=r.read().decode('utf-8','replace'); print('HTTP',k,r.status,len(h),re.sub(r'\s+',' ',h[:300]))
    except Exception as e: print('HTTP',k,'ERR',repr(e)[:200])
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(user_agent=UA,locale='ko-KR')
    for k,u in U.items():
        try:
            resp=pg.goto(u,timeout=60000,wait_until='domcontentloaded'); pg.wait_for_timeout(5000)
            t=pg.inner_text('body')[:300].replace('\n',' ')
            print('PW',k,resp.status if resp else None,pg.title(),len(pg.content()),'|',t)
        except Exception as e: print('PW',k,'ERR',repr(e)[:200])
