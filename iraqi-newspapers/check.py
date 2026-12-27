"""Daily look at every paper the app reads. Standard library only. Exit code 1 and report.md when something is wrong."""
import concurrent.futures as cf, html, re, ssl, sys, time, urllib.error, urllib.parse, urllib.request
UA = 'IraqNewspapers/1.0 (Android news reader)'
# paper: (front page, what a story's address looks like)
PAPERS = {
 'sumaria': ('https://www.alsumaria.tv/Rss/iraq-latest-news/ar', r'alsumaria\.tv/.*\d{4,}'),
 'mada': ('https://almadapaper.net/', r'/[0-9]+/?$'),
 'zaman': ('https://www.azzaman.com/category/iraqiedition/', r'azzaman\.com/(?!category|feed|page)[^/]{12,}/?$'),
 'mashriq': ('https://almashriq-news.com/?amp=1', r'/20[0-9]{2}/[0-9]{2}/[^?#]+'),
 'jadid': ('https://newsabah.com/', r'/newspaper/[0-9]+/?'),
 'taakhi': ('https://altaakhi.net/', r'/20[0-9]{2}/[0-9]{2}/[^?#]+'),
 'qalam': ('https://sawt-alqalam.com/', r'content\.php\?id=\d+'),
 'zawraa': ('https://alzawraapaper.com/content.php?ctgryid=19', r'content\.php\?id=\d+'),
 'tareeq': ('https://www.tareeqashaab.com/', r'/index\.php/.*/\d+-[^/]+'),
 'xebat': ('https://xebat.net/ku/', r'[?]p=[0-9]+'),
 'hawler': ('https://hawlerweb.net/', r'/20[0-9]{2}/[0-9]{2}/[^?#]+'),
 'alam': ('https://alaalem.com/', r'alaalem\.com/[^/]{12,}/?$'),
 'newalam': ('https://al-aalem.com/', r'al-aalem\.com/[^/]{12,}/?$'),
 'globe': ('https://kurdishglobe.krd/', r'kurdishglobe\.krd/[^/]{12,}/?$'),
 'muraqeb': ('https://almuraqeb-aliraqi.org/', r'[?]p=[0-9]+'),
 'sotaliraq': ('https://www.sotaliraq.com/', r'[?]p=[0-9]+|/20[0-9]{2}/[0-9]{2}/[^/]'),
 'baghdad': ('https://baghdadtoday.news/', r'/[0-9]+-[^/]*\.html'),
 'buratha': ('https://burathanews.com/arabic', r'/arabic/(?=[a-zA-Z]*\d)[a-zA-Z0-9]{8}/?$'),
 'shafaq': ('https://shafaq.com/ar/', r'/ar/(?!tags/|category/)[^/]+/[^/]+/?$'),
 'nina': ('https://ninanews.com/website/', r'(?i)/News/Details\?Key=[0-9]+'),
 'ina': ('https://ina.iq/ar/', r'/(?:ar/[\w-]+/)?[0-9]{5,}(?:-|/)'),
 'mustaqila': ('https://mustaqila.com/', r'mustaqila\.com/[^/]{12,}/?$'),
 'masalah': ('https://almasalah.com/', r'/archives/[0-9]+'),
 'rudaw': ('https://www.rudawarabia.net/arabic', r'/arabic/(?:[^/]+/)*[0-9]{4,}'),
 'k24': ('https://www.kurdistan24.net/ar', r'/ar/story/[0-9]+'),
 'nasiriyah': ('https://nasiriyah.org/ar/', r'/ar/post/[0-9]+'),
 'pukmedia': ('https://www.pukmedia.com/AR/Home', r'(?i)/AR/Details/[0-9]+'),
}
# These answer readers but show an empty page to the machines this check runs on.
UNSEEN_FROM_AFAR = {'tareeq'}
def get(url, patience=25):
    request = urllib.request.Request(urllib.parse.quote(url, safe=":/?&=%#+,;@~!$'()*"), headers={'User-Agent': UA, 'Accept': 'text/html,application/xml'})
    with urllib.request.urlopen(request, timeout=patience, context=ssl.create_default_context()) as answer:
        return answer.geturl(), answer.read(3_000_000).decode('utf-8', 'ignore')
def look(paper):
    front, story = PAPERS[paper]
    problem = ''
    for attempt in range(3):
        try:
            at, page = get(front)
            found = [html.unescape(x) for x in re.findall(r'(?:href=["\']|<link>)\s*([^"\'<\s]+)', page)]
            links = list(dict.fromkeys(u for u in (urllib.parse.urljoin(at, x) for x in found) if re.search(story, u)))
            if len(links) < 3:
                title = re.sub(r'\s+', ' ', html.unescape(''.join(re.findall(r'<title[^>]*>(.*?)</title>', page, re.S)[:1]))).strip()[:60]
                problem = f'opens, but shows only {len(links)} stories (design changed?) {at} [{len(page)} characters, "{title}"]'
                if paper in UNSEEN_FROM_AFAR and not links: return paper, None, 'cannot be judged from here: ' + problem
            else: return paper, True, f'{len(links)} stories'
        except urllib.error.HTTPError as failure:
            # Some sites turn robots away and still serve readers: nothing can be said from here.
            if failure.code in (401, 403, 429): return paper, None, f'cannot be judged from here ({failure.code})'
            problem = f'does not open: {failure.code}'
        except Exception as failure: problem = f'does not open: {type(failure).__name__} {str(failure)[:80]}'
        time.sleep(4 * (attempt + 1))
    return paper, False, problem
if __name__ == '__main__':
    with cf.ThreadPoolExecutor(9) as pool: results = list(pool.map(look, PAPERS))
    bad = [r for r in results if r[1] is False]
    for paper, fine, note in results: print('OK  ' if fine else '?   ' if fine is None else 'FAIL', paper.ljust(10), note)
    open('report.md', 'w', encoding='utf-8').write('\n'.join(f'- **{p}**: {n}' for p, _, n in bad))
    sys.exit(1 if bad else 0)
