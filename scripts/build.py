# -*- coding: utf-8 -*-
"""毛选书屋 · 毛泽东著作知识库 MVP — 静态站生成器。
读 data/works.json + data/concepts.json → 生成 site/ 下全站。
设计约束：数据全部内联（file:// 双击可用，无 fetch 依赖）；Ink 纸白主题；
溯源单元 = 卷/篇/段；段号为本库对求是网电子文本的编号，非纸质版页码。
"""
import json, os, re, collections, html as H, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
WORKS = json.load(open(os.path.join(ROOT, "data", "works.json"), encoding="utf-8"))
CONCEPTS = json.load(open(os.path.join(ROOT, "data", "concepts.json"), encoding="utf-8"))
PYRAMID = json.load(open(os.path.join(ROOT, "data", "pyramid.json"), encoding="utf-8"))
QUOTES = json.load(open(os.path.join(ROOT, "data", "quotes.json"), encoding="utf-8"))
_reading_path = os.path.join(ROOT, "data", "reading.json")
READING = json.load(open(_reading_path, encoding="utf-8")) if os.path.exists(_reading_path) else {}
CONCEPT_BY_ID = {c["id"]: c for c in CONCEPTS}
WORK_BY_TITLE = {w["title"]: w for w in WORKS}

VOL = "卷一"
SRC = "人民出版社《毛泽东选集》第一卷"
TOTAL_CHARS = sum(w["charCount"] for w in WORKS)
TOTAL_QUOTES = sum(len(c["quotes"]) for c in CONCEPTS)
NW = len(WORKS)
# 阅读时长估算：370 字/分钟。这个数不是拍的——金字塔路线四站
# （3780/10、6288/18、9267/25、22937/60）反推是 349~382 字/分，取中位 370。
WPM = 370
# 纠错联络：就写「1035775998 at qq.com」——纯文本，不做 mailto、不做复制按钮。
# 用户 2026-11-08 两次明确：既不要可点的超链接（等于把地址白送爬虫），
# 也不要 GitHub issue 那种绕路；读者能看见、能自己抄下来就行。
CONTACT = "1035775998 at qq.com"

def read_minutes(chars):
    """字数 → 分钟（向上取到整数分钟，最少 1 分钟）。"""
    return max(1, int(round(chars / WPM)))

def fmt_minutes(mins):
    """448 → 7 小时 28 分钟；25 → 25 分钟。"""
    if mins < 60:
        return "%d 分钟" % mins
    h, m = divmod(mins, 60)
    return "%d 小时" % h if m < 5 else "%d 小时 %d 分钟" % (h, m)

def read_time(chars):
    """字数 → 「约 25 分钟」里的时长部分。"""
    return fmt_minutes(read_minutes(chars))

TOTAL_MINS = read_minutes(TOTAL_CHARS)
# 一处定义，全站引用：篇数写死过一次「17 篇」，补到 18 篇时六处文案全错
DESC = ("毛选书屋：《毛泽东选集》第一卷结构化知识库。%d 篇正式出版文本，%d 个概念节点，"
        "%d 条溯源引文，每一段都可回溯到卷/篇/段。" % (NW, len(CONCEPTS), TOTAL_QUOTES))

def cn_num(n):
    """18 → 十八。文案里写「第一卷十八篇」比「第一卷18篇」自然。"""
    d = "〇一二三四五六七八九"
    if n < 10:
        return d[n]
    if n < 20:
        return "十" + (d[n % 10] if n % 10 else "")
    if n < 100:
        return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")
    return str(n)

def _fill_n(o):
    """数据文件里的 {n} 填成实际篇数。

    pyramid.json 的三处文案曾写死「十七篇」，补到 18 篇后页面仍说十七篇，
    而 build 不报错。改成占位符后，篇数只有 NW 一个来源。
    """
    if isinstance(o, dict):
        return {k: _fill_n(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_fill_n(v) for v in o]
    if isinstance(o, str):
        return o.replace("{n}", cn_num(NW))
    return o

PYRAMID = _fill_n(PYRAMID)

def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

# ---------- 术语 → 页内链接（占位符法避免嵌套误匹配） ----------
# 高亮用复合词/专著名，不用单字词（避免「矛盾论」被拆成「矛盾」+「论」）
TERM_LINKS = [
    ("矛盾的普遍性", "pubianxing"), ("矛盾的特殊性", "teshuxing"), ("主要矛盾", "zhuyaomaodun"),
    ("调查研究", "diaocha"), ("本本主义", "benbenzhuyi"), ("工农武装割据", "gewuzhanshi"),
    ("统一战线", "tongyizhanxian"), ("集中兵力", "jizhongbingli"), ("积极防御", "jijifangyu"),
    ("运动战", "yundongzhan"), ("群众路线", "qunzhongluxian"), ("阶级分析", "jiejifenxi"),
    ("农民问题", "nongmin"), ("经济工作", "jingji"), ("党内错误思想", "jiuzhengcuowu"),
    ("星星之火", "xingxingzhihuo"), ("矛盾论", "maodun"), ("实践论", "shijian"),
    ("井冈山", "jinggangshan"), ("歼灭战", "jizhongbingli"),
]
TERM_LINKS.sort(key=lambda x: len(x[0]), reverse=True)

def link_terms(text, depth):
    t = esc(text)
    p = "../" * depth
    marks = []
    for i, (name, cid) in enumerate(TERM_LINKS):
        tok = "\x01%d\x01" % i
        if name in t:
            t = t.replace(name, tok)
            marks.append((tok, '<a class="term" href="%sconcepts/%s.html">%s</a>' % (p, cid, esc(name))))
    for tok, tag in marks:
        t = t.replace(tok, tag)
    return t

# ---------- 原版注释：编号解析 + 正文锚点 ----------
# 原文正文里的注释标记是〔N〕，注释正文也以〔N〕开头。编号一律以注释文本自带的为准。
NOTE_PAT = __import__("re").compile(r"〔(\d+)〕")


def split_note_series(raw_notes):
    """拆开一篇的注释，返回 (本篇 {编号: 正文}, 混进来的外篇注释列表)。

    编号取自注释文本自带的〔N〕，**不依赖数组下标**：注释条数与正文标记数并不相等
    （《中国革命战争的战略问题》53 条注释／52 处标记，《中国共产党在抗日时期的任务》
    29 段里 25 处标记），按下标配对会整体错位。

    **编号一旦回退，就说明换了一篇。**《中国共产党在抗日时期的任务》36 条注里，
    前 22 条是本篇的，第 23 条起又从〔1〕开始——那是同日另一篇
    《为争取千百万群众进入抗日民族统一战线而斗争》的注，本篇正文里没有对应标记。
    旧实现直接按编号覆盖，结果是〔1〕—〔14〕的弹层全部显示成那另一篇的解释，
    正文上标点的却是本篇的事：14 处错注，构建和死链检查都发现不了。
    """
    out, foreign, seen = {}, [], set()
    for n in raw_notes or []:
        t = (n or "").strip()
        if not t:
            continue
        m = NOTE_PAT.match(t)
        if m:
            num = int(m.group(1))
            if num in seen:
                foreign.append(t)
                continue
            seen.add(num)
            out[num] = t[m.end():].strip()
        else:
            # 无编号的题解类：接在最大编号之后，且不与已有号冲突
            num = (max(out) if out else 0) + 1
            while num in seen:
                num += 1
            seen.add(num)
            out[num] = t
    return out, foreign


def parse_notes(raw_notes):
    """本篇注释 {编号: 正文}；外篇注释不参与渲染（由 check_site 单独报数）。"""
    return split_note_series(raw_notes)[0]


# 全卷注释计数只算各篇自己的。首页原先把 works.json 的数组长度当条数（314），
# 其中 14 条是另一篇的注，页面实际渲染不到，数字与内容对不上。
NOTE_MAPS = {w["id"]: parse_notes(w.get("notes")) for w in WORKS}
FOREIGN_NOTES = {w["id"]: split_note_series(w.get("notes"))[1] for w in WORKS}
TOTAL_NOTES = sum(len(m) for m in NOTE_MAPS.values())


def add_note_refs(html, notemap):
    """把正文里的〔N〕换成可点的上标。

    只有该编号的注释确实存在时才加，否则原样保留——有标记无注释时
    生成一个点不开的死锚点，比不加更糟。
    """
    if not notemap:
        return html

    def rep(m):
        n = int(m.group(1))
        if n not in notemap:
            return m.group(0)
        return ('<sup class="nref" id="r%d"><a href="#n%d" data-note="n%d"'
                ' title="注释 %d">〔%d〕</a></sup>') % (n, n, n, n, n)

    return NOTE_PAT.sub(rep, html)


def date_disp(w):
    return (w["date"] or "").strip("（）") or "日期待考"

# ---------- 引文片段（以关键词为中心的窗口 + 高亮） ----------
def quote_snippet(text, keyword, width=64):
    idx = text.find(keyword)
    if idx < 0 and len(keyword) >= 6:
        idx = text.find(keyword[:6])
    if idx < 0:
        s, e, core, mark = 0, min(len(text), width * 2), None, None
    else:
        s = max(0, idx - width)
        e = min(len(text), idx + len(keyword) + width)
        core = text[idx:idx + len(keyword)]
    snip = text[s:e]
    lead = "……" if s > 0 else ""
    tail = "……" if e < len(text) else ""
    out = esc(lead + snip + tail)
    if core:
        out = out.replace(esc(core), "<mark>%s</mark>" % esc(core), 1)
    return out

# ---------- 页面骨架与 Umami 统计预埋 ----------
# 上线后填入 Umami Cloud 的 Website ID，重新运行 build.py 即可自动开启全站 PV/UV 与自定义事件统计
UMAMI_WEBSITE_ID = ""

NAV = [
    ("index.html", "首页", 0),
    ("pyramid.html", "怎么读", 0),
    ("works.html", "读原文", 0),
    ("concepts.html", "查百科", 0),
    ("quotes.html", "摘金句", 0),
]

WORK_HOOKS = {
    "v1-001": "开篇第一句就问「谁是我们的敌人，谁是我们的朋友」，按经济地位给中国社会各阶级画像。",
    "v1-002": "实地考察湖南五县 32 天，用一手见闻回答农民运动是「糟得很」还是「好得很」。",
    "v1-003": "白色政权四面包围下，为什么一小块红色政权能长期存在？给出五条硬条件。",
    "v1-004": "井冈山一年实战复盘：怎么建党、怎么练兵、怎么在封锁下管好根据地经济。",
    "v1-005": "古田会议决议：逐条拆解红军里的八种非无产阶级思想，确立思想建党原则。",
    "v1-006": "有人悲观问「红旗到底打得多久」，毛泽东用现象与实质的分析写下「星星之火，可以燎原」。",
    "v1-007": "「没有调查，没有发言权」的出处，专治只看文件不看实际的本本主义。",
    "v1-008": "根据地面对封锁与扩红任务，讲清前线打仗为什么离不开后方经济建设。",
    "v1-009": "用最简明可操作的标准划清地主、富农、中农、贫农与工人，供查田运动直接对照。",
    "v1-010": "说明苏区经济政策如何兼顾国营、合作社与私人经济，把市场与供给盘活。",
    "v1-011": "先帮老乡解决缺盐、缺房、缺医的切身难题，群众才会真正聚拢过来。",
    "v1-012": "华北事变后，讲清为什么必须建立抗日统一战线、怎么团结中间力量。",
    "v1-013": "全卷最长（四万字），总结十年红军作战规律与以弱胜强的打法。",
    "v1-014": "西安事变和平解决之际，用一页短文把政治立场与谈判底线交代得清清楚楚。",
    "v1-015": "全面抗战前夕，说明中日矛盾成为主要矛盾后，国内阶级矛盾为何暂时让位。",
    "v1-016": "紧接上一篇，讲清怎样把抗日主张落到行动上，争取千百万群众进入统一战线。",
    "v1-017": "在延安窑洞把十二年经验凝成认识论：认识从实践来，再到实践里接受检验。",
    "v1-018": "把复杂局势拆解为主次矛盾与矛盾主要方面，学会「牵牛鼻子」而不是平均用力。",
}

def page(title, body, depth, active="", extra_head=""):
    p = "../" * depth
    page_assets = '\n<link rel="stylesheet" href="assets/home.css?v=6">' if active == "index" else ""
    nav = []
    for href, label, _ in NAV:
        cls = ' class="on" aria-current="page"' if href.startswith(active) and active else ""
        nav.append('<a href="%s%s"%s>%s</a>' % (p, href, cls, label))
    history = """<button id="history-open" type="button" title="阅读历史" aria-label="阅读历史" aria-haspopup="dialog">
<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 4v6h6M3 10a9 9 0 1 1 2 8M12 7v5l4 2"/></svg></button>""" if active == "works" and not depth else ""
    if active == "works" or (active == "concepts" and not depth):
        page_assets = f'\n<link rel="stylesheet" href="{p}assets/reading.css?v=1">'
    if active == "works":
        page_assets += f'\n<script defer src="{p}assets/reading.js?v=1"></script>'
    if extra_head:
        page_assets += "\n" + extra_head
    umami = (
        '\n<script defer src="https://cloud.umami.is/script.js" data-website-id="%s"></script>' % UMAMI_WEBSITE_ID
        if UMAMI_WEBSITE_ID else ""
    )
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%s · 毛选书屋</title>
<meta name="description" content="%s">
<link rel="preload" href="%sassets/heading.woff2?v=1000" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="%sassets/style.css?v=1002">%s%s
</head>
<body>
<header class="topbar"><div class="topbar-in">
<a class="brand" href="%sindex.html"><svg viewBox="0 0 36 36" width="34" height="34" aria-hidden="true"><rect x="1" y="1" width="34" height="34" rx="5" fill="#b13222"/><path d="M6 10q6-1 12 3q6-4 12-3v16q-6-1-12 3q-6-4-12-3ZM18 13v16M9 15l6 2m-6 2 6 2m6-4 6-2m-6 6 6-2" stroke="#fff9e9" stroke-width="1.7" fill="none"/></svg>毛选书屋</a>
<nav class="nav" id="nav" aria-label="主导航">%s</nav>
<div class="searchbox"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg><input id="q" type="search" aria-label="搜索篇名、原文或注释" aria-keyshortcuts="/" placeholder="搜索篇名、原文或注释" enterkeyhint="search" autocomplete="off" data-root="%s"><kbd>/</kbd></div>%s
</div></header>
%s
<footer class="footer"><div class="wrap"><div class="bd">
<p><b>毛选书屋</b> · 依据%s（求是网电子文本）逐字收录；导读与释义为本站整理，段号为本站段落编号。</p>
<p>纠错联络：%s</p>
</div></div></footer>
<script src="%sassets/app.js?v=1002"></script>
</body>
</html>""" % (title, DESC, p, p, page_assets, umami, p, "".join(nav), p, history, body, SRC, CONTACT, p)

def write(path, content):
    full = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)

# ---------- 1. 首页 ----------
def chronology():
    by_year = collections.defaultdict(list)
    for w in WORKS:
        by_year[w["dateKey"][:4]].append(w)
    buttons, panels = [], []
    for year, group in by_year.items():
        active = not buttons
        ticks = "<i></i>" * len(group)
        buttons.append(f'<button aria-controls="y{year}" aria-pressed="{str(active).lower()}" aria-label="{year} 年，{len(group)} 篇"><span>{ticks}</span>{year}</button>')
        rows = "".join(f"""<a href="works/{w['id']}.html"><time datetime="{w['dateKey']}">{dk_disp(w['dateKey'])}</time>
<strong>{esc(w['title'])}</strong><small>{len(w['paragraphs'])} 段　·　约 {read_time(w['charCount'])}</small><span aria-hidden="true">→</span></a>""" for w in group)
        panels.append(f'<div class="year-list" id="y{year}"{"" if active else " hidden"}>{rows}</div>')
    return f"""<section class="section chronology" id="years">
<div class="year-title"><h2>年代索引</h2><a href="works.html">全卷目录 · {NW} 篇　→</a></div>
<div class="ticks" role="group" aria-label="选择年份">{''.join(buttons)}</div>
{''.join(panels)}</section>"""


def method_cards():
    picks = []
    for n, (url, title, question, meta) in enumerate([
        ("pyramid", "怎么读", "从四篇入手，理清全卷脉络。", "阅读指南"),
        ("works", "读原文", "按年代或阅读时长选一篇。", f"{len(WORKS)} 篇著作"),
        ("concepts", "查百科", "查人物和概念，回到原文看语境。", "20 个核心概念"),
        ("quotes", "摘金句", "收藏原句，制作分享卡。", f"{len(QUOTES['items'])} 条引文"),
    ]):
        picks.append(f"""<a class="pick" href="{url}.html">
<div class="plate"><img alt="" src="assets/leaf{n}.webp" width="800" height="380"><span>0{n+1}</span></div>
<h3>{title}</h3><p>{question}</p>
<small>{meta}<b aria-hidden="true">↗</b></small></a>""")
    return "".join(picks)


def build_index():
    picks = []
    for n, (idx, question) in enumerate([
        (1, "怎样看清各阶级的利益和立场？"),
        (6, "为什么说星星之火可以燎原？"),
        (17, "认识从哪里来，又怎样检验？"),
        (18, "多种矛盾并存时，怎样找出主要矛盾？")
    ], 1):
        w = WORKS[idx-1]
        picks.append(f"""<a class="question" href="works/{w['id']}.html">
<i>0{n}</i><div><strong>{question}</strong><small>《{esc(w['title'])}》· 约 {read_time(w['charCount'])}</small></div><span aria-hidden="true">→</span></a>""")
    body = """
<section class="cover">
<img class="cover-art" src="assets/cover-ink-wide.jpg" width="2016" height="756" alt="" fetchpriority="high">
<div class="wrap">
<div class="years">1925 <i></i> 1937</div>
<h1>毛泽东选集<span>第一卷</span></h1>
<p>人民出版社　·　%d 篇著作　·　%d 条原版注释</p>
<div class="open-book"><a href="works/v1-001.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M2 4q5-1 10 2q5-3 10-2v15q-5-1-10 2q-5-3-10-2ZM12 6v15"/></svg>开始阅读</a><a href="works.html">全卷目录　→</a></div>
</div></section>
<div class="wrap">
<section class="section picks">
<div class="pick-head"><h2>四种读法</h2></div>
<div class="leaves">%s</div>
</section>
<section class="section pair">
<div class="questions"><h2>带着问题读</h2>%s</div>
<div class="daily"><div class="daily-head"><strong>今日一篇</strong><button type="button" class="shuffle-btn" id="today-shuffle" data-umami-event="today-shuffle">⟳　换一篇</button></div>
<div id="today" aria-live="polite"></div></div>
</section>
%s
</div>""" % (NW, TOTAL_NOTES, method_cards(), "".join(picks), chronology())
    # 今日一篇数据内联（附一句话入坑看点）
    brief = [{"t": w["title"], "d": date_disp(w), "c": w["charCount"], "r": read_time(w["charCount"]), "u": "works/%s.html" % w["id"], "h": WORK_HOOKS.get(w["id"], "")} for w in WORKS]
    body += '<script>window.__TODAY__=%s;</script>' % json.dumps(brief, ensure_ascii=False)
    write("index.html", page("首页", body, 0, "index"))

# ---------- 2. 时期轴（篇目清单 + 页末各阶段的主要矛盾） ----------
def dk_disp(dk):
    """1925-12-01 -> 1925.12.01；只到月份的写成 1925.12"""
    return (dk or "—").replace("-", ".")


WORKS_CSS = """<style>
.catalog .duration-meta{margin-left:auto;display:flex;align-items:center;gap:14px;font-size:14px;color:var(--ink-2)}
.catalog .duration-meta output{margin-left:0}
.catalog .read-stat{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;background:#f7efe1;border:1px solid #e4d6be;color:var(--ink-2);font-size:13px;white-space:nowrap}
.catalog .read-stat b{color:var(--red);font-weight:700}
.catalog .period-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:6px 16px}
.catalog .period-sub{font-size:13px;color:var(--ink-3);font-weight:400;letter-spacing:.02em}
.catalog .period-contradiction{width:100%;margin-top:4px;font-size:13.5px;line-height:1.55;color:var(--ink-2);font-weight:400}
.catalog .period-contradiction b{color:var(--teal);font-weight:600;margin-right:4px}
.catalog .work-row{display:grid;grid-template-columns:46px minmax(0,1fr) auto auto;align-items:center;column-gap:16px;row-gap:3px}
.catalog .work-row .no{grid-column:1;grid-row:1 / span 2;align-self:start;padding-top:2px}
.catalog .work-row .tt{grid-column:2;grid-row:1}
.catalog .work-row .hk{grid-column:2;grid-row:2;font-size:13.5px;line-height:1.55;color:var(--ink-3)}
.catalog .work-row .dt{grid-column:3;grid-row:1;justify-self:end;white-space:nowrap}
.catalog .work-row .ct{grid-column:3;grid-row:2;justify-self:end;white-space:nowrap}
.catalog .work-row .read-seal{grid-column:4;grid-row:1 / span 2;display:none;align-items:center;justify-content:center;padding:2px 7px;border:1px solid #d9a79d;border-radius:3px;background:#fdf4f1;color:var(--red);font-size:12px;line-height:1.35;letter-spacing:.08em;white-space:nowrap}
.catalog .work-row.is-read .read-seal{display:inline-flex}
.catalog .work-row:hover .hk{color:var(--ink-2)}
.catalog .maodun-link{margin-top:32px;padding-top:20px;border-top:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:14px;color:var(--ink-3)}
.catalog .maodun-link a{color:var(--teal);font-weight:600;text-decoration:none}
.catalog .maodun-link a:hover{text-decoration:underline}
@media(max-width:860px){
  .catalog .work-row{grid-template-columns:40px minmax(0,1fr) auto;column-gap:12px}
  .catalog .work-row .dt{grid-column:2;grid-row:3;justify-self:start;font-size:12.5px}
  .catalog .work-row .ct{grid-column:2;grid-row:4;justify-self:start;font-size:12.5px}
  .catalog .work-row .read-seal{grid-column:3;grid-row:1 / span 2;align-self:start;margin-top:2px}
}
@media(max-width:680px){
  .catalog .duration-meta{grid-column:1 / -1;margin-left:0;justify-content:space-between;padding-top:4px}
  .catalog .period-head{flex-direction:column;gap:2px}
  .catalog .work-row .hk{font-size:13px}
}
</style>"""

WORK_SHORT_HOOKS = {
    "v1-001": "按经济地位画像，分清谁是敌、谁是友。",
    "v1-002": "五县实地考察，回应农运是「好得很」。",
    "v1-003": "白色包围下，红色政权能存在的五条条件。",
    "v1-004": "井冈山实战复盘：建党、练兵与管经济。",
    "v1-005": "古田会议决议，拆解党内八种错误思想。",
    "v1-006": "回应悲观疑问，讲清星星之火可以燎原。",
    "v1-007": "「没有调查，没有发言权」，专治教条。",
    "v1-008": "讲清前线打仗为何离不开后方经济建设。",
    "v1-009": "简明标准划清农村各阶级，供查田对照。",
    "v1-010": "兼顾国营、合作社与私营，盘活苏区经济。",
    "v1-011": "先解决老乡缺盐缺医难题，再谈发动群众。",
    "v1-012": "华北事变后，讲清为何建立抗日统一战线。",
    "v1-013": "全卷最长，总结十年红军以弱胜强打法。",
    "v1-014": "西安事变之际，一页短文亮明政治底线。",
    "v1-015": "抗战前夕，说明中日矛盾如何成为主要矛盾。",
    "v1-016": "把抗日主张落到行动，争取千百万群众。",
    "v1-017": "延安认识论：认识从实践来，回实践检验。",
    "v1-018": "拆解主次矛盾，学会「牵牛鼻子」看全局。",
}

WORKS_STAGES = [
    ("1", "第一阶段 · 第一次国内革命战争时期（1925–1927）",
     "大革命风云涌起，先分清谁是敌、谁是友。",
     "人民大众（工农与革命力量） ⇄ 帝国主义支持的北洋军阀与封建买办势力。",
     range(1, 3)),
    ("2", "第二阶段 · 井冈山与苏区岁月（1928–1934）",
     "深入农村建根据地，在封锁中摸索建党治军。",
     "工农红军与苏区人民 ⇄ 国民党反动派与封建地主阶级（国内战争主导）。",
     range(3, 12)),
    ("3", "第三阶段 · 长征之后与抗战前夜（1935–1937）",
     "落脚陕北直面国难，总结战略与方法论。",
     "中华民族 ⇄ 日本帝国主义（民族矛盾上升为主要矛盾，国内阶级矛盾暂时让位）。",
     range(12, 19)),
]


def build_works():
    groups = []
    for stage_no, stage_title, stage_sub, stage_contra, order_range in WORKS_STAGES:
        ws = [w for w in WORKS if w["order"] in order_range]
        if not ws:
            continue
        rows = []
        for w in ws:
            hk = WORK_SHORT_HOOKS.get(w["id"], WORK_HOOKS.get(w["id"], ""))
            rows.append(
                """<a class="work-row" data-minutes="%d" data-paras="%d" href="works/%s.html"><span class="no">%03d</span><span class="tt">%s</span><span class="hk">%s</span><span class="dt">%s</span><span class="ct">%s 字 · 约 %s</span><span class="read-seal" aria-label="已读">已读</span></a>"""
                % (read_minutes(w["charCount"]), len(w["paragraphs"]), w["id"], w["order"],
                   esc(w["title"]), esc(hk), esc(date_disp(w)), "{:,}".format(w["charCount"]),
                   read_time(w["charCount"]))
            )
        groups.append(
            """<div class="period-group" data-stage="%s">
<div class="period-head"><span class="pn">%s</span><span class="period-sub">%s</span><div class="period-contradiction"><b>当时主要矛盾</b>%s</div></div>
%s
</div>""" % (stage_no, esc(stage_title), esc(stage_sub), esc(stage_contra), "\n".join(rows))
        )
    body = """<main class="wrap catalog">
<header class="front">
<h1>读原文</h1><p>全卷 %d 篇，按写作时间（1925–1937）分三个历史阶段排列。</p>
</header>
<a class="resume" hidden><span>继续阅读</span><strong></strong><span></span></a>
<dialog id="history" aria-labelledby="history-title">
<form method="dialog"><strong id="history-title">阅读历史</strong><button aria-label="关闭">×</button></form>
<div id="history-list"></div>
</dialog>
<div class="duration" role="group" aria-label="按阅读时长筛选">
<button aria-pressed="true" data-time="all">全部篇目</button>
<button aria-pressed="false" data-time="short">15 分钟内</button>
<button aria-pressed="false" data-time="medium">16–30 分钟</button>
<button aria-pressed="false" data-time="long">30 分钟以上</button>
<span class="duration-meta"><span class="read-stat" id="read-stat">已读 <b>0</b> / %d 篇</span><output>%d 篇</output></span></div>
%s
<div class="maodun-link"><span>十二年间主要矛盾如何切换？</span><a href="tool-maodun.html">看《矛盾论》五格主要矛盾原文对照 →</a></div>
</main>
<script>(function(){var readingKey='zxl.reading.v1';var rows=Array.prototype.slice.call(document.querySelectorAll('.work-row'));var statEl=document.getElementById('read-stat');function syncReadBadges(){var readSet=new Set();try{var list=JSON.parse(localStorage.getItem(readingKey)||'[]');if(Array.isArray(list)){list.forEach(function(r){if(r&&/^v1-0(0[1-9]|1[0-8])\\.html$/.test(r.file)&&Number.isInteger(r.n)&&r.n>0){readSet.add('works/'+r.file);}});}}catch(e){}var done=0;rows.forEach(function(row){var hit=readSet.has(row.getAttribute('href'));row.classList.toggle('is-read',hit);if(hit)done++;});if(statEl)statEl.innerHTML='已读 <b>'+done+'</b> / '+rows.length+' 篇';}syncReadBadges();window.addEventListener('pageshow',syncReadBadges);window.addEventListener('storage',syncReadBadges);})();</script>""" % (NW, NW, NW, "\n".join(groups))
    write("works.html", page("读原文", body, 0, "works", extra_head=WORKS_CSS))

# ---------- 3. 阅读页 ----------
# 无编号的小标题逐篇校对，避免把短引语、设问和列表项误作标题。
SECTION_PARAS = {
    2: {1, 3, 5, 12, 14, 16, 18, 23},
    3: {12},  # 接上段「四　湘赣边界的割据局面」
    4: {1, 9, 12, 28, 37, 42, 48, 53},
    5: {2, 23, 33, 42, 46, 50, 59, 66},
    12: {1, 33, 44, 56},
    15: {1, 13, 24},
    16: {2, 7, 15, 24, 26, 28, 30},
}


# 没有小标题的篇目按行文转折选段，文字直接截取自正文。
OUTLINE_PARAS = {
    1: {2, 4, 5, 6, 7, 8, 9, 10},
    6: {1, 2, 3, 4, 5, 6, 7, 9, 11, 14, 15, 17, 18},
    8: {1, 2, 3, 5, 6, 7, 8, 9, 10},
    10: {1, 3, 5, 7, 8, 9, 10, 11, 12, 13, 14},
    11: {2, 4, 6, 7, 9, 11, 12},
    14: {1, 2, 3, 4, 5, 6, 7},
    17: {1, 4, 5, 7, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 21, 22, 25},
}


def build_work(w):
    idx = w["order"] - 1
    prev_w = WORKS[idx - 1] if idx > 0 else None
    next_w = WORKS[idx + 1] if idx < len(WORKS) - 1 else None
    # 关联概念：quotes 命中本篇的概念
    rel = [c for c in CONCEPTS if any(q["work"] == w["title"] for q in c["quotes"])]
    rel_tags = "".join('<a href="../concepts/%s.html">%s</a>' % (c["id"], esc(c["name"])) for c in rel)
    # 原版注释：编号 → 正文。正文里的〔N〕点开就是它
    notemap = parse_notes(w.get("notes"))
    used_notes = set()
    for p in w["paragraphs"]:
        for m in NOTE_PAT.findall(p):
            used_notes.add(int(m))
    # 正文
    paras = []
    outline = ['<a href="#start">篇首</a>']
    for i, p in enumerate(w["paragraphs"], 1):
        tag = None
        if (p == w["period"] or i in SECTION_PARAS.get(w["order"], ())
                or re.match(r"^[一二三四五六七八九十]+　|^第[一二三四五六七八九十]+章", p)):
            tag = "h2"
        elif re.match(r"^第[一二三四五六七八九十]+[节件]", p) or (w["order"] == 7 and i in range(44, 57, 2)):
            tag = "h3"
        if (tag and p != w["period"]) or i in OUTLINE_PARAS.get(w["order"], ()):
            label = p if tag or len(p) <= 24 else p[:24] + "…"
            outline.append(f'<a href="#p{i}" title="{esc(label)}">{esc(label)}</a>')
        rendered = add_note_refs(link_terms(p, 1), notemap)
        if tag:
            attrs = ' class="era"' if p == w["period"] else ''
            rendered = f"<{tag}{attrs}>{rendered}</{tag}>"
        cls = "para sec" if tag else "para"
        paras.append('<div class="%s" id="p%d">%s<a class="pno" aria-label="第 %d 段" href="#p%d">%d</a></div>' % (
            cls, i, rendered, i, i, i))
    intro = ""
    if w.get("intro"):
        intro = '<div class="intro-box"><span class="lb">题解</span>%s</div>' % esc(w["intro"])
    # 注释列表：只有正文里真的出现过这个编号，才给回链——否则是死锚点
    notes = ""
    if notemap:
        items = "".join(
            '<div class="note-item" id="n%d">'
            '<span class="note-no">%d</span>'
            '<span class="note-tx">%s</span>%s</div>' % (
                k, k, esc(v),
                ' <a class="note-back" href="#r%d" title="回到正文">↩</a>' % k if k in used_notes else "")
            for k, v in sorted(notemap.items()))
        outline.append('<a href="#notes">注释</a>')
        notes = ('<details class="notes-toggle" id="notes"><summary>原版注释 %d 条</summary>'
                 '<div class="notes-body">%s</div></details>') % (len(notemap), items)

    # 篇内导读：题目与出处共同校对，读前按需展开段号。
    rd = READING.get(w["id"]) or {}
    guide_before = guide_after = ""
    for item in rd.get("before", []) + rd.get("after", []):
        if not item["paras"] or len(item["paras"]) != len(item["cue"]):
            raise ValueError(f"{w['id']} 导读缺少出处：{item['q']}")
        for n, cue in zip(item["paras"], item["cue"]):
            if not 0 < n <= len(w["paragraphs"]) or not cue or cue not in w["paragraphs"][n-1]:
                raise ValueError(f"{w['id']} 导读第 {n} 段锚词失配：{cue}")
    if rd.get("before"):
        questions = []
        for i, item in enumerate(rd["before"], 1):
            links = "".join(f'<a href="#p{n}">第 {n} 段</a>' for n in item["paras"])
            questions.append(f"""<li><details class="source">
<summary><i aria-hidden="true">{i:02}</i><span>{esc(item['q'])}</span><small><span>查看出处</span><span>收起出处</span></small></summary>
<div>{links}</div></details></li>""")
        guide_before = ('<details class="preface" open><summary>读前思考</summary>'
                        '<ol class="guide-before">%s</ol></details>') % "".join(questions)
    if rd.get("after"):
        gi = "".join(
            '<li>%s <span class="guide-at">%s</span></li>' % (
                esc(x["q"]),
                " · ".join('<a href="#p%d">第 %d 段</a>' % (n, n) for n in x.get("paras", [])))
            for x in rd["after"])
        guide_after = ('<div class="guide guide-after">'
                       '<div class="guide-hd"><span class="guide-lb">读后自查</span></div>'
                       '<ol class="guide-list">%s</ol></div>') % gi
    prev_html = '<a href="%s.html">← 上一篇 · %s</a>' % (prev_w["id"], esc(prev_w["title"])) if prev_w else "<span></span>"
    next_html = '<a class="next" href="%s.html">下一篇 · %s →</a>' % (next_w["id"], esc(next_w["title"])) if next_w else "<span></span>"
    body = """<div class="narrow read-wide" id="start">
<nav class="outline" aria-label="篇内导航">
<button id="outline-toggle" aria-expanded="false" aria-controls="outline-panel">篇内导航</button>
<div id="outline-panel">
<a class="volume-link" href="../works.html"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h15M7 12h15M7 19h15M1 5h3M1 12h3M1 19h3"/></svg>全卷目录</a>
<strong>篇内导航</strong>
<div class="outline-list">%s</div>
</div>
</nav>
<aside class="rail" aria-label="阅读工具">
<span id="percent">0%%</span>
<button id="jump"><svg viewBox="0 0 24 24"><path d="M8 6h13M8 12h13M8 18h13M3 6h2M3 12h2M3 18h2"/></svg>段落</button>
<button id="settings"><b>Aa</b>排版</button>
<button id="bookmark"><svg viewBox="0 0 24 24"><path d="M5 3h14v18l-7-5-7 5z"/></svg>书签</button>
<button id="memo"><svg viewBox="0 0 24 24"><path d="M3 20l1-5L16 3q2-2 4 0t0 4L8 19zM14 5l5 5M12 21h10"/></svg>摘记</button>
<button id="annotations"><svg viewBox="0 0 24 24"><path d="M2 5q5-3 10 0 5-3 10 0v15q-5-3-10 0-5-3-10 0zM12 5v15"/></svg>注释</button>
<button id="focus" aria-pressed="false"><svg viewBox="0 0 24 24"><path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/></svg><em>专注</em></button>
<a href="#start" aria-label="回顶部" title="回顶部"><svg viewBox="0 0 24 24"><path d="M12 21V4m-7 7 7-7 7 7"/></svg></a>
</aside>
<dialog id="reader" aria-labelledby="panel-name">
<form method="dialog"><strong id="panel-name">段落导航</strong><button aria-label="关闭">×</button></form>
<div id="paragraphs"></div>
<div id="library" hidden>
<label>保存位置<select id="position"></select></label>
<textarea id="thought" maxlength="3000" rows="4" placeholder="写下此段的摘记…" aria-label="摘记内容"></textarea>
<button id="save-record"></button>
<p id="feedback" role="status"></p>
<div id="records"></div>
</div>
<div id="layout" hidden>
<div>正文字号 <button id="smaller" aria-label="减小字号">−</button><output id="size"></output><button id="larger" aria-label="增大字号">＋</button></div>
<div>正文字体 <button data-face="sans">黑体</button><button data-face="serif">宋体</button></div>
<div>行距 <button data-space="1.75">紧凑</button><button data-space="2.05">舒展</button></div>
</div></dialog>
<div class="read-head">
<div class="crumb"><a href="../index.html">首页</a> / <a href="../works.html">全卷目录</a> / %s · %s</div>
<h1>%s</h1>
<div class="read-meta"><span>%s</span><span>%d 段</span><span>%s 字</span><span>%s</span></div>
%s
%s
</div>
<article class="article">%s</article>
%s
%s
<div style="margin-top:8px"><div style="font-size:12px;color:var(--ink-3);letter-spacing:0.2em">本篇涉及的概念</div><div class="related-concepts">%s</div></div>
<div class="read-foot">%s%s</div>
</div>""" % ("".join(outline), esc(VOL), esc(w["period"] or ""), esc(w["title"]), esc(date_disp(w)),
             len(w["paragraphs"]), "{:,}".format(w["charCount"]), read_time(w["charCount"]), intro, guide_before,
             "".join(paras), guide_after, notes,
             rel_tags or "<span style='font-size:13px;color:var(--ink-3)'>暂无</span>", prev_html, next_html)
    write("works/%s.html" % w["id"], page(w["title"], body, 1, "works"))

# ---------- 4a. 附：注释里的另一本书 ----------
# 只读注释、不读正文：把 314 条注按「人 / 事件 / 名词」重排一遍，就是一张 1925—1937 的政治地图。
# 全部在构建时从 works.json 现算，不另存数据文件——同一份东西存两处，早晚会走偏。
CN_NUM = str.maketrans("〇一二三四五六七八九", "0123456789")
DOC_PAT = re.compile(r"^([\u4e00-\u9fa5·]{2,6})[（(]([〇一二三四五六七八九]{4})[—―－\-─]+"
                     r"([〇一二三四五六七八九]{4})[）)](.*)$", re.S)
YEAR_PAT = re.compile(r"^([〇一二三四五六七八九]{4})年")
TERM_PAT = re.compile(r"^(这里|这|那时)?(是)?指")
ANY_YEAR = re.compile(r"([〇一二三四五六七八九]{4})")


def cn2num(s):
    s = s.translate(CN_NUM)
    return int(s) if s.isdigit() else None


def note_entries():
    """把原版注释拆成 (篇, 编号, 正文, 所在段号) 四元组。

    段号是注释标记〔N〕在正文里出现的那一段，用于「点回原文」——
    没有段号说明正文里没有对应标记，条目照样保留，只是不给链接。
    """
    out = []
    for w in WORKS:
        for num, text in parse_notes(w.get("notes")).items():
            para = None
            for i, p in enumerate(w["paragraphs"], 1):
                if "〔%d〕" % num in p:
                    para = i
                    break
            out.append((w, num, text, para))
    return out


def term_head(w, num, para):
    """取正文上标前面那几个字当词头，清理「如自耕农」「们从…的五卅运动」这类上下文。"""
    if not para:
        return ""
    ppr = w["paragraphs"][para - 1]
    i = ppr.find("〔%d〕" % num)
    if i <= 0:
        return ""
    m = re.search(r"([\u4e00-\u9fa5A-Za-z0-9“”\"]{2,12})$", ppr[max(0, i - 16):i])
    if not m:
        return ""
    h = m.group(1)
    if "的" in h:
        h = h.rsplit("的", 1)[1] or h
    h = re.sub(r"^(例如|比如|所谓|这些|那些|这个|一个|如|即|是|和|与|及|其)", "", h)
    if re.match(r"^[〇一二三四五六七八九十]+年$", h) or h.startswith(("那", "这")):
        return ""
    return h if 2 <= len(h) <= 7 else ""


def note_book():
    """附录节：四小节 —— 谁是谁 / 词与物 / 哪一年被解释得最多 / 注出来的年表。

    词与物紧跟谁是谁：两节都是「按条查」的索引（查人、查词），年份分布与年表
    是「按年读」的连续叙事，分开放，读者不必在两种读法之间来回跳。

    刻意不做「按人名聚合成百科」：314 条注里带生卒年的人物小传只有十几条，
    人名几乎不重复，聚不出词条空间，硬做只会得到一堆只有一条的空壳。
    """
    N = note_entries()

    people = {}
    for w, num, text, para in N:
        m = DOC_PAT.match(text)
        if m:
            people.setdefault(m.group(1), {
                "born": cn2num(m.group(2)), "died": cn2num(m.group(3)),
                "tail": m.group(4).lstrip("，,"), "items": []})["items"].append((w, para))

    events = []
    for w, num, text, para in N:
        m = YEAR_PAT.match(text)
        if m and cn2num(m.group(1)):
            events.append({"year": cn2num(m.group(1)), "brief": text.split("。")[0],
                           "w": w, "para": para, "dups": 0})

    terms = [(term_head(w, num, para), (w, para, text.split("。")[0] + "。"))
             for w, num, text, para in N if TERM_PAT.match(text)]
    terms = [(h, t) for h, t in terms if h]

    yearh = collections.Counter()
    for _, _, text, _ in N:
        for y in ANY_YEAR.findall(text):
            v = cn2num(y)
            if v and 1900 <= v <= 1949:
                yearh[v] += 1

    # --- 谁是谁 ---
    ppl = []
    for name, p in sorted(people.items(), key=lambda kv: (-len(kv[1]["items"]), kv[1]["born"])):
        multi = '<span class="nb-pp-cnt">%d 处</span>' % len(p["items"]) if len(p["items"]) > 1 else ""
        srcs = "、".join("《%s》<a href=\"works/%s.html#p%d\">p%d</a>" % (esc(w["title"]), w["id"], para, para)
                        for w, para in p["items"] if para) or "正文中未找到对应标记"
        ppl.append("""<div class="nb-pp">
<div class="nb-pp-hd"><span class="nb-pp-nm">%s</span>%s<span class="nb-pp-yr">%d—%d</span></div>
<div class="nb-pp-tx" onclick="this.classList.toggle('open')">%s</div>
<div class="nb-pp-ft">%s</div></div>""" % (esc(name), multi, p["born"], p["died"], esc(p["tail"]), srcs))

    # --- 年份分布（内联 SVG，颜色走 CSS 变量，不烤死色值） ---
    bars = [(y, c) for y, c in sorted(yearh.items()) if 1921 <= y <= 1939 and c >= 2]
    mx = max(c for _, c in bars) if bars else 1
    W_, H_ = 640, len(bars) * 21 + 4
    svg = ['<svg viewBox="0 0 640 %d" style="width:100%%;max-width:640px;height:auto" role="img" '
           'aria-label="注释里各年份被提到的次数">' % H_]
    for i, (y, c) in enumerate(bars):
        yy = i * 21
        svg.append('<text x="42" y="%d" font-size="11" fill="var(--ink-3)" text-anchor="end">%d</text>' % (yy + 11, y))
        # 一种颜色到底：曾按次数深浅分两档，但门槛 8 是人拍的，读者只会问「为什么这条浅」
        svg.append('<rect x="52" y="%d" width="%.1f" height="10" fill="var(--teal)" opacity="0.8"/>'
                   % (yy + 2, c / mx * 490))
        svg.append('<text x="%.1f" y="%d" font-size="10.5" fill="var(--ink-3)">%d</text>'
                   % (56 + c / mx * 490, yy + 11, c))
    svg.append("</svg>")
    top2 = collections.Counter(yearh).most_common(2)
    y_txt = "、".join("%d 年 %d 次" % (y, c) for y, c in top2)

    # --- 注出来的年表 ---
    seen, by_year = {}, collections.OrderedDict()
    for e in sorted(events, key=lambda x: x["year"]):
        key = re.sub(r"\s+", "", e["brief"])[:26]
        if key in seen:
            seen[key]["dups"] += 1
            continue
        seen[key] = e
        # 与年份分布图同一区间：这一节讲的是 1925—1937 的那个人事现场，
        # 1951 年那条是《选集》出版说明一类的后记，混进来会打断时间线
        if 1921 <= e["year"] <= 1949:
            by_year.setdefault(e["year"], []).append(e)

    ev = []
    for y in sorted(by_year):
        rows = by_year[y]
        inner = "".join('<div class="nb-ev-b">%s%s <a href="works/%s.html#p%d">p%d ↗</a></div>'
                        % (esc(r["brief"]), ("（另 %d 处同注）" % r["dups"]) if r["dups"] else "",
                           r["w"]["id"], r["para"] or 0, r["para"] or 0) for r in rows)
        ev.append("<details%s><summary><b>%d</b>%d 条注释解释这一年</summary>%s</details>"
                  % (" open" if y == (top2[0][0] if top2 else 0) else "", y, len(rows), inner))

    # --- 词与物（修正错位词头，按词头与释义双重去重） ---
    TERM_HEAD_FIX = {
        ("v1-003", 8, "割据"): "一九二七年各地起义",
        ("v1-013", 137, "广州起义"): "一九二七年各地起义",
        ("v1-015", 7, "八月致国民党书"): "九月民主共和国决议",
    }
    uniq, used_h, used_def = [], set(), set()
    for h, t in terms:
        h = TERM_HEAD_FIX.get((t[0]["id"], t[1], h), h)
        def_key = re.sub(r"\s+", "", t[2])
        if h in used_h or def_key in used_def:
            continue
        used_h.add(h)
        used_def.add(def_key)
        uniq.append((h, t))
    tm = "".join('<div class="nb-tm-item"><b class="nb-tm-h">%s</b>%s<span>《%s》<a href="works/%s.html#p%d">p%d ↗</a></span></div>'
                 % (esc(h), esc(t[2]), esc(t[0]["title"]), t[0]["id"], t[1] or 0, t[1] or 0)
                 for h, t in uniq[:24])

    body = """<div class="nb" id="notes">
<div class="nb-kind">附录</div>
<h2>注释里的另一本书</h2>
<p class="nb-lede">正文十六万字讲道理，三百多条原版注释讲人事。把注释抽出来重排，就是一张 1925—1937 年的政治人物与事件地图。</p>
<div class="stats">
<div class="stat"><div class="n">%d</div><div class="l">条原版注释</div></div>
<div class="stat"><div class="n">%d</div><div class="l">条人物小传</div></div>
<div class="stat"><div class="n">%d</div><div class="l">条名词释义</div></div>
<div class="stat"><div class="n">%d</div><div class="l">条事件编年</div></div>
</div>
<p class="nb-note">以下条目均自动提取自原版注释，点段号可回正文核对。</p>

<section class="nb-sec"><h3>一 · 谁是谁</h3>
<p class="nb-hint">注释里带生卒年的条目，本身就是一篇小传：原名、籍贯、做过什么、怎么死的。点正文可展开全文，点段号回到他被提到的那一句。</p>
<div class="nb-ppl">%s</div></section>

<section class="nb-sec"><h3>二 · 词与物</h3>
<p class="nb-hint">正文里带〔N〕的地方，多数就是被解释的那个词。把词头抽成索引：自耕农、挨户团、五卅运动——今天听着陌生的，注释里一句讲清。</p>
<div class="nb-tm">%s</div></section>

<section class="nb-sec"><h3>三 · 注出来的年表</h3>
<p class="nb-hint">以年份开头的注释，本身就是记事条目。按年份归拢，不用读正文，也能排出一条时间线。</p>
<div class="nb-ev">%s</div></section>

<section class="nb-sec"><h3>四 · 哪一年被解释得最多</h3>
<p class="nb-hint">统计 %d 条注释里出现的年份（1921 年以前与 1939 年以后的零散条目未画）。出现最多的是 %s。同一个年份被反复解释，说明那一年的事，几乎每篇文章都要交代一次。</p>
<div style="max-width:640px">%s</div></section>
</div>""" % (len(N), sum(len(p["items"]) for p in people.values()), len(terms), len(events),
             "".join(ppl), tm, "".join(ev), len(N), y_txt, "".join(svg))
    return body


# ---------- 4. 概念索引 ----------
def evolution_rows():
    """跨概念的演变链：只列有两个以上节点的概念，按数据里的时间顺序串起来。"""
    rows = []
    for c in CONCEPTS:
        if len(c["evolution"]) >= 2:
            # 卷外篇的目标题名自带书名号（《农村调查》的序言和跋），别再套一层
            chain = " → ".join("%s%s" % (e["dateKey"],
                                         e["work"] if e["work"].startswith("《") else "《%s》" % e["work"])
                               for e in c["evolution"])
            rows.append('<div class="evo-item"><span class="dt">%d 节点</span><span class="wk"><a href="concepts/%s.html">%s</a></span><span class="nt">%s</span></div>' % (
                len(c["evolution"]), c["id"], esc(c["name"]), esc(chain)))
    return "".join(rows)


CONCEPTS_CSS = """<style>
.enc-filter-bar{display:flex;align-items:center;gap:12px;margin:14px 0 18px;flex-wrap:wrap}
.enc-filter-input{flex:1;min-width:220px;max-width:440px;padding:9px 14px;border:1px solid var(--line-2);border-radius:6px;background:#fff;color:var(--ink);font-size:14.5px;outline:none}
.enc-filter-input:focus{border-color:var(--teal);box-shadow:0 0 0 2px rgba(28,110,104,.12)}
.enc-filter-hint{font-size:13px;color:var(--ink-3)}
.cat-pills{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 24px}
.cat-pill{padding:5px 13px;border:1px solid var(--line-2);border-radius:999px;background:#fff;color:var(--ink-2);font-size:13.5px;cursor:pointer;transition:all .15s}
.cat-pill:hover{border-color:var(--teal);color:var(--teal)}
.cat-pill.on{background:var(--teal);border-color:var(--teal);color:#fff;font-weight:600}
.cc-badge{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:3px;background:rgba(28,110,104,.12);color:var(--teal);font-size:11.5px;font-weight:600;vertical-align:1px}
</style>"""


def build_concepts_index():
    cats = {}
    for c in CONCEPTS:
        cats.setdefault(c["category"], []).append(c)
    pills = ['<button type="button" class="cat-pill on" data-cat="all" aria-pressed="true">全部（%d）</button>' % len(CONCEPTS)]
    for cat, cs in cats.items():
        pills.append('<button type="button" class="cat-pill" data-cat="%s" aria-pressed="false">%s（%d）</button>' % (esc(cat), esc(cat), len(cs)))
    blocks = []
    for cat, cs in cats.items():
        cards = []
        for c in cs:
            ref = c["quotes"][0]
            badge = '<span class="cc-badge">含图解</span>' if c["id"] == "zhuyaomaodun" else ""
            cards.append(f"""<a class="cc" data-cat="{esc(cat)}" href="concepts/{c['id']}.html">
<strong class="nm">{esc(c['name'])}{badge}</strong><span class="one">{esc(c['oneliner'])}</span>
<small>《{esc(ref['work'])}》第 {ref['para']} 段<span aria-hidden="true">→</span></small></a>""")
        items = "".join(cards)
        blocks.append("""<div class="cat-block" data-cat="%s" style="margin-bottom:34px"><div class="cat-head"><span class="pn">%s</span><span class="pr">%d 个节点</span></div><div class="concept-grid">%s</div></div>""" % (esc(cat), esc(cat), len(cs), items))
    body = """<div class="wrap encyclopedia">
<header class="front">
<h1>查百科</h1><p>收录 %d 个核心概念，以及 %d 条原版注释中的人物、词条与年表。</p></header>
<div class="enc-filter-bar">
<input id="enc-filter" class="enc-filter-input" type="search" placeholder="页内过滤概念、人物、词条或年份…" aria-label="页内过滤百科内容" autocomplete="off">
<span id="enc-filter-hint" class="enc-filter-hint" aria-live="polite"></span>
</div>
<div class="enc-tabs" role="group" aria-label="切换百科视角">
<button type="button" class="enc-tab on" data-enc="concepts">核心概念（%d）</button>
<button type="button" class="enc-tab" data-enc="notes">注释百科（人物 · 词条 · 年表）</button>
</div>
<div class="enc-pane on" id="enc-concepts">
<div class="cat-pills" id="cat-pills" role="group" aria-label="按分类筛选概念">%s</div>
%s<div class="section sec-end" id="enc-evo-sec" style="border-top:1px solid var(--line);margin-top:10px">
<h2>概念演变链</h2>
<p class="desc">同一个概念在不同篇里的提法变化，按写作时间串成一条线。点概念名进那一页看逐条说明。</p>
<div class="evo">%s</div>
</div></div>
<div class="enc-pane" id="enc-notes">%s</div>
<script>(function(){
var tabs=document.querySelectorAll('.enc-tab');
var filterInput=document.getElementById('enc-filter');
var filterHint=document.getElementById('enc-filter-hint');
var pills=document.querySelectorAll('.cat-pill');
var activeTab='concepts',activeCat='all';
function sw(k){
  activeTab=k;
  tabs.forEach(function(b){b.classList.toggle('on',b.getAttribute('data-enc')===k);b.setAttribute('aria-pressed',b.classList.contains('on'));});
  document.getElementById('enc-concepts').classList.toggle('on',k==='concepts');
  document.getElementById('enc-notes').classList.toggle('on',k==='notes');
  applyFilter();
}
function applyFilter(){
  var kw=(filterInput?filterInput.value:'').trim().toLowerCase();
  if(activeTab==='concepts'){
    var shown=0;
    document.querySelectorAll('.cat-block').forEach(function(blk){
      var cat=blk.getAttribute('data-cat');
      var catOk=(activeCat==='all'||cat===activeCat);
      var blkShown=0;
      blk.querySelectorAll('.cc').forEach(function(card){
        var hit=catOk&&(!kw||card.textContent.toLowerCase().indexOf(kw)>=0);
        card.hidden=!hit;
        if(hit){blkShown++;shown++;}
      });
      blk.hidden=(blkShown===0);
    });
    var evo=document.getElementById('enc-evo-sec');
    if(evo) evo.hidden=!!kw||(activeCat!=='all');
    if(filterHint) filterHint.textContent=kw?('核心概念命中 '+shown+' 条'):'';
  }else{
    var nShown=0;
    document.querySelectorAll('#enc-notes .nb-pp, #enc-notes .nb-tm-item').forEach(function(el){
      var hit=!kw||el.textContent.toLowerCase().indexOf(kw)>=0;
      el.hidden=!hit;
      if(hit) nShown++;
    });
    document.querySelectorAll('#enc-notes .nb-ev details').forEach(function(det){
      var rows=det.querySelectorAll('.nb-ev-b');
      var rShown=0;
      rows.forEach(function(r){
        var hit=!kw||r.textContent.toLowerCase().indexOf(kw)>=0||det.querySelector('summary').textContent.toLowerCase().indexOf(kw)>=0;
        r.hidden=!hit;
        if(hit){rShown++;nShown++;}
      });
      det.hidden=(rShown===0);
      if(kw&&rShown>0) det.open=true;
    });
    if(filterHint) filterHint.textContent=kw?('注释百科命中 '+nShown+' 条'):'';
  }
}
tabs.forEach(function(b){b.addEventListener('click',function(){sw(b.getAttribute('data-enc'));});});
pills.forEach(function(p){p.addEventListener('click',function(){
  activeCat=p.getAttribute('data-cat');
  pills.forEach(function(x){var on=x===p;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on?'true':'false');});
  applyFilter();
});});
if(filterInput) filterInput.addEventListener('input',applyFilter);
sw(location.hash==='#notes'?'notes':'concepts');
})();</script>
</div>""" % (len(CONCEPTS), TOTAL_NOTES, len(CONCEPTS), "".join(pills), "".join(blocks), evolution_rows(), note_book())
    write("concepts.html", page("查百科", body, 0, "concepts", extra_head=CONCEPTS_CSS))

# ---------- 5. 概念页 ----------
CONCEPT_BY_NAME = {c["name"]: c for c in CONCEPTS}

def build_concept(c):
    quotes = []
    for q in c["quotes"]:
        w = [x for x in WORKS if x["title"] == q["work"]][0]
        quotes.append("""<div class="quote"><div class="qt">%s</div>
<div class="qm"><span>%s · %s · <a href="../works/%s.html#p%d">第 %d 段 ↗</a></span><span>%s</span></div></div>""" % (
            quote_snippet(q["text"], q.get("keyword", ""), 64), esc(VOL), esc(q["work"]), w["id"], q["para"], q["para"], esc(q["note"])))
    essence = "".join("<li>%s</li>" % esc(e) for e in c["essence"])
    evo = []
    for e in c["evolution"]:
        out = '<span class="out">（%s，本库未收电子文本）</span>' % e.get("vol", "后续卷次") if e.get("outside") else ""
        wk = '<a href="../works/%s.html">%s</a>%s' % ([x for x in WORKS if x["title"] == e["work"]][0]["id"], esc(e["work"]), out) if not e.get("outside") else esc(e["work"]) + out
        evo.append('<div class="evo-item"><span class="dt">%s</span><span class="wk">%s</span><span class="nt">%s</span></div>' % (esc(e["dateKey"]), wk, esc(e["note"])))

    # 区分关联概念与关联篇目，空列表不渲染标题
    rel_concepts, seen_cids = [], set()
    rel_works, seen_wids = [], set()
    for name in c.get("related") or []:
        if name in CONCEPT_BY_NAME:
            rc = CONCEPT_BY_NAME[name]
            if rc["id"] != c["id"] and rc["id"] not in seen_cids:
                seen_cids.add(rc["id"])
                rel_concepts.append('<a href="%s.html">%s</a>' % (rc["id"], esc(rc["name"])))
        elif name in WORK_BY_TITLE:
            rw = WORK_BY_TITLE[name]
            if rw["id"] not in seen_wids:
                seen_wids.add(rw["id"])
                rel_works.append('<a href="../works/%s.html">%s</a>' % (rw["id"], esc(rw["title"])))
    for rid in c.get("relatedIds") or []:
        if rid not in seen_wids:
            w = [x for x in WORKS if x["id"] == rid][0]
            seen_wids.add(rid)
            rel_works.append('<a href="../works/%s.html">%s</a>' % (rid, esc(w["title"])))

    rel_sections = ""
    if rel_concepts:
        rel_sections += '<div class="section"><h2>关联概念</h2><div class="related-concepts">%s</div></div>' % "".join(rel_concepts)
    if rel_works:
        rel_sections += '<div class="section"><h2>关联篇目</h2><div class="related-concepts">%s</div></div>' % "".join(rel_works)

    qa = "".join('<div class="q">%s</div><div class="a">%s</div>' % (esc(x["q"]), esc(x["a"])) for x in c["qa"])
    qa_section = ('<div class="section"><h2>常见疑问</h2><div class="qa">%s</div></div>' % qa) if qa else ""
    maodun_embed = tool_section(depth=1) if c["id"] == "zhuyaomaodun" else ""
    body = """<div class="narrow">
<div class="crumb" style="font-size:14px;color:var(--ink-3);margin-bottom:14px"><a href="../index.html" style="color:var(--ink-3);text-decoration:none">首页</a> / <a href="../concepts.html" style="color:var(--ink-3);text-decoration:none">查百科</a> / %s</div>
<div class="concept-head">
<div class="cat">%s</div>
<h1>%s</h1>
<div class="oneliner">%s</div>
</div>
<div class="section"><h2>核心要义</h2><ul class="essence">%s</ul></div>
%s
<div class="section"><h2>原话精选</h2>%s</div>
<div class="section"><h2>思想演变</h2><div class="evo">%s</div></div>
%s
%s
</div>""" % (esc(c["category"]), esc(c["category"]), esc(c["name"]), esc(c["oneliner"]),
             essence, maodun_embed, "".join(quotes), "".join(evo), rel_sections, qa_section)
    write("concepts/%s.html" % c["id"], page(c["name"], body, 1, "concepts"))

# ---------- 6. 旧地址跳转（timeline / tool-maodun 都收进时期轴页） ----------
def build_redirects():
    """早先 timeline.html 是独立地址，被外部链接过，现在内容合进 works.html，
    这个地址只留跳转，别让老链接 404。"""
    pages = [
        ("timeline.html", "时期轴", "旧地址：时期轴已移到", "时期轴", "works.html", ""),
    ]
    for fn, title, label, dest, url, anchor in pages:
        write(fn, """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%s · 毛选书屋</title>
<link rel="canonical" href="%s%s">
<meta http-equiv="refresh" content="0; url=%s%s">
</head>
<body>
<p style="font-family:system-ui,-apple-system,'Microsoft YaHei',sans-serif;padding:40px 24px;line-height:1.8">%s<a href="%s%s" style="color:#0F766E">%s</a>，正在跳转。</p>
</body>
</html>
""" % (title, url, anchor, url, anchor, label, url, anchor, dest))

# ---------- 7. 各阶段的主要矛盾（时期轴页末，旧地址留跳转） ----------
# 这一块的规矩（2026-11-09 用户定，别改回去）：只写原文说过的话。
# 原文没下的判断——哪一年算转折、哪一次事变之后主要矛盾变了——不进卡片，
# 只进块末的注；注里要写清「现在通行的说法是什么、出处是哪本书」。
# 宁可少写一格，也不替原文下判断。卡片名也照原文的说法起，不套党史分期。
def para_of(title, n):
    """某篇第 n 段原文（1 起算，与阅读页 #pn 锚点同一套编号）。"""
    ps = [p if isinstance(p, str) else p.get("text", "") for p in WORK_BY_TITLE[title]["paragraphs"]]
    return ps[n - 1]


def tool_section(depth=0):
    """同一批矛盾在不同阶段，主要的那一对会变。每一格都落到原文：下面几段能按格点亮。"""
    p = "../" * depth
    quotes = []
    for q in TOOL_QUOTES:
        title = q.get("work", "矛盾论")
        wid = WORK_BY_TITLE[title]["id"]
        quotes.append("""<a class="quote yj-q" data-for="%s" href="%sworks/%s.html#p%d"><div class="qt">%s</div><div class="qm"><span>《%s》第 %d 段 ↗</span><span>%s</span></div></a>""" % (
            ",".join(q["for"]), p, wid, q["para"], quote_snippet(para_of(title, q["para"]), q["kw"], 52),
            esc(title), q["para"], esc(q["note"])))
    html = """<div class="section" id="maodun" style="border-top:1px solid var(--line);margin-top:44px;padding-top:30px">
<h2>各阶段的主要矛盾</h2>
<p class="desc">按《矛盾论》第四节原话拆成 5 种情形。点击切换，下方同步列出对应原文。</p>
<div class="tool-legend">
<span class="k"><span class="sw" style="background:var(--cloth)"></span><b>主要矛盾</b> 决定本阶段性质</span>
<span class="k"><span class="sw" style="background:#C8C5BB"></span><b>次要矛盾</b> 暂时让位、并未消失</span>
<span class="k"><span class="sw" style="background:#fff;border:1px solid var(--cloth)"></span><b>主要方面</b> 矛盾内部占上风的一方</span>
</div>
<div class="tool-stage">
<div class="tool-tabs" id="tabs"></div>
<div id="scene"></div>
</div>
<div class="tool-explain" id="explain"></div>
<div class="tool-quote">《矛盾论》第四节：「任何过程如果有多数矛盾存在的话，其中必定有一种是主要的，起着领导的、决定的作用，其他则处于次要和服从的地位。」<a href="%sworks/@MD@.html#p65" style="color:var(--teal);text-decoration:none">第 65 段 ↗</a></div>
<details class="notes-toggle" style="margin:14px 0 24px"><summary>文献校注 3 条（分期口径与年份说明）</summary>
<div class="tool-fn" style="margin-top:12px">
<p id="fn1"><b>注 1　为何不按「大革命 / 土地革命 / 抗战」分期。</b>那是通行党史分期，非《矛盾论》原文分法。本卷卡片严格照原文，党史分期口径见《中国共产党历史》第一卷与《中国共产党简史》。</p>
<p id="fn2"><b>注 2　1931、1935、1937 年份口径差异。</b>第 61 段以「目前的中日战争」（1937）为例，未提 1931 与 1935；通行党史写九一八（1931）后民族矛盾上升、华北事变（1935）后成主要矛盾，本库不将通行表述混作原文判断。</p>
<p id="fn3"><b>注 3　「帝国主义和封建阶级的同盟」与「北洋军阀」。</b>第 62 段原文用「同盟」涵盖大革命与十年土地革命战争两段，教科书所称北洋军阀是封建阶级当时的具体代表，本站从原文。</p>
</div></details>
<div class="yj" id="yuju-wrap">
<h2>原文依据</h2>
<p class="desc" id="yuju-cap">以下为当前情形对应的原文，点段号可回正文核对。</p>
<div id="yuju">%s</div>
</div>
</div>""" % (p, "".join(quotes))
    html = html.replace("@MD@", WORK_BY_TITLE["矛盾论"]["id"])
    return html + '<script>window.__TOOL__=%s;</script>' % json.dumps(TOOL_SCENES, ensure_ascii=False)


def build_tool():
    """独立工具页 tool-maodun.html：各阶段的主要矛盾。"""
    body = """<div class="wrap" style="padding-top:40px">
<div class="crumb" style="font-size:14px;color:var(--ink-3)"><a href="index.html" style="color:var(--ink-3);text-decoration:none">首页</a> / <a href="pyramid.html" style="color:var(--ink-3);text-decoration:none">怎么读</a> / 各阶段的主要矛盾</div>
%s
</div>""" % tool_section().replace(' style="border-top:1px solid var(--line);margin-top:44px;padding-top:30px"', '')
    write("tool-maodun.html", page("各阶段的主要矛盾", body, 0, "pyramid"))


# 五格＝《矛盾论》第四节原文的五处：第 45 段（根本矛盾，贯穿全程）、第 61 段（侵略战争）、
# 第 62 段（温和形式压迫＋统治阶级投降结盟）、第 63 段（阵线公开分成两极）、第 59 段（资本主义原例）。
# 每一格的 main / secondary / egs 都能在该段原文里找到对应词句；找不到的就不写，
# 宁可让「次要矛盾」空着，用 secnote 说明原文没列——不拿通行的史学叙述来填空。
TOOL_SCENES = [
    {"key": "a", "name": "根本矛盾 · 贯穿全程", "group": "中国 · 根本矛盾与三种情形",
     "phase": "《矛盾论》第 45 段",
     "tag": "根本矛盾 · 性质不变的那一层",
     "main": "反帝反封建的民主革命　对　半殖民地半封建的旧中国",
     "sides": ["反帝反封建的民主革命", "半殖民地半封建的旧中国"], "aspectMain": "",
     "secondary": [],
     "secnote": "原文写明这一层贯穿整个民主革命过程，不随阶段换人；下面三格才随局势切换。",
     "change": "二十多年历经辛亥革命、大革命、土地革命到抗战，阶段不断切换，反帝反封建的根本性质没变。",
     "egs": [],
     "note": "先记住这一层底线：下面三格讲的主要矛盾都是阶段性的，根本矛盾从头到尾没变。",
     "fn": "1"},
    {"key": "b", "name": "情形一 · 侵略战争", "group": "中国 · 根本矛盾与三种情形",
     "phase": "《矛盾论》第 61 段",
     "main": "帝国主义　对　中国",
     "sides": ["帝国主义", "中国（内部各阶级暂时团结）"], "aspectMain": "",
     "secondary": ["国内各阶级的一切矛盾", "封建制度和人民大众的矛盾"],
     "secnote": "国内矛盾暂时降到次要和服从地位，让位不等于消失。",
     "change": "帝国主义发动直接侵略战争时，除叛国分子外，国内各阶级暂时团结起来举行民族战争。",
     "egs": ["鸦片战争（一八四○）", "中日战争（一八九四）", "义和团战争（一九○○）", "目前的中日战争（一九三七）"],
     "note": "外敌入侵时，民族矛盾压倒一切国内矛盾。",
     "fn": "2"},
    {"key": "c", "name": "情形二 · 温和压迫", "group": "中国 · 根本矛盾与三种情形",
     "phase": "《矛盾论》第 62 段",
     "main": "人民大众　对　帝国主义和封建阶级的同盟",
     "sides": ["帝国主义和封建阶级的同盟", "人民大众"], "aspectMain": "",
     "secondary": [],
     "secnote": "原文未逐条列次要矛盾，指出帝国主义间接援助反动派，使国内矛盾特别尖锐。",
     "change": "帝国主义改用政治、经济、文化压迫，统治阶级向其投降结盟，人民大众以国内战争反抗这一同盟。",
     "egs": ["辛亥革命战争", "一九二四年至一九二七年的革命战争", "一九二七年以后的十年土地革命战争", "军阀战争"],
     "note": "帝国主义不直接出兵、靠扶持国内反动派统治时，主要矛盾落在国内。",
     "fn": "3"},
    {"key": "d", "name": "情形三 · 阵线分裂", "group": "中国 · 根本矛盾与三种情形",
     "phase": "《矛盾论》第 63 段",
     "main": "外国帝国主义和国内反动派　对　人民大众",
     "sides": ["外国帝国主义和国内反动派", "人民大众"], "aspectMain": "",
     "secondary": [],
     "secnote": "原文未逐条列举，只说明其他矛盾受这一对主要矛盾规定和影响。",
     "change": "国内革命威胁到帝国主义根本利益时，帝国主义便分化革命阵线或直接武装干涉，两边公开站成两极。",
     "egs": ["十月革命后武装干涉俄国", "一九二七年蒋介石叛变"],
     "note": "原文举的两个例子分别对应「武装干涉」与「分化阵线」。",
     "fn": ""},
    {"key": "e", "name": "对照 · 资本主义社会", "group": "《矛盾论》原例（对照）",
     "phase": "《矛盾论》第 59 段",
     "tag": "主要矛盾 · 原文对照例",
     "main": "无产阶级　对　资产阶级",
     "sides": ["资产阶级", "无产阶级"], "aspectMain": "资产阶级",
     "secondary": ["残存的封建阶级和资产阶级", "农民小资产者和资产阶级", "无产阶级和农民小资产者", "自由资产阶级和垄断资产阶级", "资产阶级民主主义和法西斯主义", "资本主义国家相互间", "帝国主义和殖民地"],
     "secnote": "以上七对均由原文第 59 段列出，全部受主要矛盾规定和影响。",
     "change": "先定主要矛盾（无产阶级对资产阶级），再看矛盾主要方面（资产阶级占上风），由此决定社会性质。",
     "egs": [],
     "note": "这是原文拿来作对照的参照系，说明「主要矛盾规定其他矛盾」。",
     "fn": ""},
]

# 原文依据：篇名 + 段号 + 摘句关键词 + 对应哪一格（a–e 见 TOOL_SCENES 的 key）。
# 段号一律 1 起算，与阅读页 #pn 锚点同源，点进去就是这一句所在的那一段。
TOOL_QUOTES = [
    {"work": "矛盾论", "para": 45, "kw": "根本矛盾的性质", "for": ["a"], "note": "根本矛盾：二十多年不变"},
    {"work": "矛盾论", "para": 58, "kw": "必有一种是主要的矛盾", "for": ["a", "b", "c", "d", "e"], "note": "方法：多数矛盾里先找出主要的"},
    {"work": "矛盾论", "para": 64, "kw": "只有一种主要的矛盾", "for": ["a", "b", "c", "d", "e"], "note": "各阶段只有一种主要矛盾"},
    {"work": "矛盾论", "para": 61, "kw": "目前的中日战争", "for": ["b"], "note": "侵略战争：民族矛盾成主要"},
    {"work": "矛盾论", "para": 62, "kw": "帝国主义和封建阶级的同盟", "for": ["c"], "note": "温和压迫：反对帝国主义与封建阶级的同盟"},
    {"work": "矛盾论", "para": 63, "kw": "分化革命阵线", "for": ["d"], "note": "阵线公开分成两极"},
    {"work": "矛盾论", "para": 59, "kw": "无产阶级和资产阶级这两个矛盾着的力量是主要的矛盾", "for": ["e"], "note": "资本主义社会的主要矛盾与原例"},
    {"work": "矛盾论", "para": 66, "kw": "矛盾的主要方面", "for": ["e"], "note": "主要方面决定性质"},
    {"work": "矛盾论", "para": 69, "kw": "在资本主义社会中", "for": ["e"], "note": "性质随主要方面变化"},
    {"work": "中国共产党在抗日时期的任务", "para": 2, "kw": "中日矛盾成为主要的矛盾", "for": ["b"], "note": "1937：中日矛盾成主要"},
    {"work": "中国共产党在抗日时期的任务", "para": 9, "kw": "本身依然存在着", "for": ["b"], "note": "次要矛盾不等于消失"},
]

# ---------- 7.5 金字塔（先问，再答，三根柱子） ----------
def concept_chip(cid):
    c = CONCEPT_BY_ID[cid]
    return '<a class="chip" href="concepts/%s.html">%s</a>' % (cid, esc(c["name"]))

def branch_card(b, with_chips):
    chips = ('<div class="pyr-br-concepts"><div class="pyr-br-concepts-lb">%d 个概念</div><div class="pyr-chips">%s</div></div>'
             % (len(b["conceptIds"]), "".join(concept_chip(cid) for cid in b["conceptIds"]))) if with_chips else ""
    return """<div class="pyr-br" id="b-%s">
<div class="pyr-br-q">%s</div>
<div class="pyr-br-hd"><span class="pyr-key">%s</span><span class="pyr-br-nm">%s</span></div>
<div class="pyr-br-claim">%s</div>
<div class="pyr-br-logic">%s</div>
%s</div>""" % (b["slug"], esc(b["question"]), esc(b["key"]), esc(b["name"]),
                 esc(b["claim"]), esc(b["logic"]), chips)

def layer_block(level, q, inner, note, raw_note=False):
    q_html = '<div class="td-q">%s</div>' % esc(q) if q else ""
    n_html = '<div class="td-note">%s</div>' % (note if raw_note else esc(note)) if note else ""
    return """<div class="td-layer">
<div class="td-lv">%s</div>
%s
<div class="td-a">%s</div>
%s
</div>""" % (esc(level), q_html, inner, n_html)

def route_section():
    """页末：四篇读通全书。形态沿用最初那版独立页——编号、日期、问句、引文、
    读完带走，站与站之间一句过渡。数据在 pyramid.json 的 route 段；
    引文逐字，段号 1 基，cue 逐条核对。"""
    R = PYRAMID.get("route")
    if not R:
        return ""
    wmap = {w["id"]: w for w in WORKS}
    out = []
    for s in R["stations"]:
        w = wmap.get(s["wid"])
        if not w:
            raise SystemExit("导读站 %s 指向不存在的篇目 %s" % (s["no"], s["wid"]))
        paras = w["paragraphs"]
        qs = []
        for k, q in enumerate(s["quote"]):
            n = q["para"]
            if not (0 < n <= len(paras)):
                raise SystemExit("导读 %s 段号越界 p%d" % (s["no"], n))
            if q["text"] not in paras[n - 1]:
                raise SystemExit("导读 %s 引文不在第 %d 段原文里（段号可能位移）" % (s["no"], n))
            if q["cue"] not in paras[n - 1]:
                raise SystemExit("导读 %s 锚词失配 p%d（期望含「%s」）" % (s["no"], n, q["cue"]))
            # 分两段引就要交代中间省了多少：本站的底线是「省略也算改动」，
            # 所以不写含糊的省略号，直接告诉读者省了几个字。
            gap = ""
            if k:
                pv, p = s["quote"][k - 1], paras[n - 1]
                if pv["para"] == n:
                    a = p.find(pv["text"]) + len(pv["text"])
                    b = p.find(q["text"])
                    if b > a >= len(pv["text"]):
                        gap = '<p class="gap">（此处省略原文 %d 字）</p>' % (b - a)
                else:
                    gap = '<p class="gap">（原文另起一段，中间略去若干句）</p>'
            qs.append(gap + "<p>%s</p>" % esc(q["text"]))
        pn = s["quote"][0]["para"]
        out.append("""<div class="st" id="r-%s">
<div class="st-no">%s</div>
<div>
<div class="st-meta">%s · %s 字 · %s</div>
<h3>%s</h3>
<p class="st-q"><span class="qlab">问</span>%s</p>
<blockquote class="st-blk">%s<cite>《%s》 <a href="works/%s.html#p%d">第 %d 段 ↗</a> · <a href="works/%s.html">读全文 ↗</a></cite></blockquote>
<div class="st-take"><b>读完带走</b>%s</div>
</div></div>""" % (s["no"], s["no"], esc(s["date"]), "{:,}".format(s["chars"]), esc(s["mins"]),
                 esc(s["title"]), esc(s["q"]), "".join(qs), esc(s["title"]),
                 s["wid"], pn, pn, s["wid"], esc(s["take"])))
        if s.get("bridge"):
            out.append('<div class="st-link"><div></div><p>%s</p></div>' % esc(s["bridge"]))
    chars = sum(s["chars"] for s in R["stations"])
    mins = sum(int("".join(ch for ch in s["mins"] if ch.isdigit())) for s in R["stations"])
    kicker_html = ('<div class="rt-kind">%s</div>\n' % esc(R["kicker"])) if R.get("kicker") else ""
    return """<section class="rt-sec" id="route">
%s<h2>%s</h2>
<p class="rt-intro">%s</p>
<p class="rt-stat">%d 篇 · %s 字 · 占全卷 %.0f%% · 读完约 %d 小时</p>
<div class="rt">%s</div>
</section>""" % (kicker_html, esc(R["title"]), esc(R["intro"]),
                 len(R["stations"]), "{:,}".format(chars), chars / TOTAL_CHARS * 100,
                 max(1, round(mins / 60)), "".join(out))


def shijian_section():
    """《实践论》四阶段认识回路互动工坊。"""
    stages = [
        ("01", "感性印象", "刚接触新事物时，只能看到表面现象、片面与外部联系（如初到延安考察头两天、工人早期砸机器）。", [("实践论", 6), ("实践论", 10), ("实践论", 11), ("实践论", 14)]),
        ("02", "理性飞跃", "同类感觉在实践里反复多次后，经过去粗取精整理，头脑发生突变，生出概念、判断与推理。", [("实践论", 7), ("实践论", 14), ("实践论", 16)]),
        ("03", "实践检验", "懂得规律只走完一半路；必须带着计划方案回到实践里改造世界，达到预想结果才算证实。", [("实践论", 4), ("实践论", 18), ("实践论", 19)]),
        ("04", "循环往复", "客观过程向前推移，思想落后变右倾、超前变左倾空谈；实践、认识、再实践、再认识循环上升。", [("实践论", 20), ("实践论", 21), ("实践论", 22), ("实践论", 25)]),
    ]
    data = []
    btns = []
    for idx, (num, short, desc, refs) in enumerate(stages):
        links = "".join('<a href="works/v1-017.html#p%d">《%s》第 %d 段 ↗</a>' % (pno, esc(t), pno) for t, pno in refs)
        data.append({"desc": desc, "links": links})
        btns.append('<button type="button" class="sj-step%s" data-sj="%d" data-umami-event="shijian-stage"><small>阶段 %s</small><strong>%s</strong></button>' % (" on" if idx == 0 else "", idx, num, short))
    return """<section class="section" id="shijian" style="border-top:1px solid var(--line);margin-top:44px;padding-top:30px">
<h2>《实践论》四阶段认识回路</h2>
<p class="desc">认识怎么从零散经验变成靠谱方法？点选四个阶段，直达《实践论》原段核对。</p>
<div class="sj-row" id="sj-row">%s</div>
<div class="sj-panel" id="sj-panel"><p>%s</p><div class="sj-links">%s</div></div>
<script>(function(){var D=%s;var row=document.getElementById('sj-row'),p=document.getElementById('sj-panel');if(!row||!p)return;row.addEventListener('click',function(e){var b=e.target.closest('.sj-step');if(!b)return;var i=+b.getAttribute('data-sj');row.querySelectorAll('.sj-step').forEach(function(x){x.classList.toggle('on',x===b);});p.innerHTML='<p>'+D[i].desc+'</p><div class="sj-links">'+D[i].links+'</div>';});})();</script>
</section>""" % ("".join(btns), esc(data[0]["desc"]), data[0]["links"], json.dumps(data, ensure_ascii=False))


PYRAMID_CSS = """<style>
.guide-sec{border-top:1px solid var(--line);margin-top:44px;padding-top:30px}
.guide-sec h2{font-family:var(--display);font-size:24px;font-weight:700;color:var(--ink)}
.guide-sec .desc{font-size:15px;color:var(--ink-3);margin:6px 0 18px}
.starter-ladder{display:flex;flex-direction:column}
.starter-rung{background:#fff;border:1px solid var(--line);border-left:3px solid var(--terracotta);border-radius:6px;padding:18px 20px}
.starter-rung-hd{display:flex;align-items:center;justify-content:space-between;gap:10px;padding-bottom:12px;margin-bottom:12px;border-bottom:1px solid var(--line)}
.starter-rung-title{display:flex;align-items:center;gap:10px;font-family:var(--display);font-size:18px;font-weight:700;color:var(--ink);margin:0;line-height:1.35}
.starter-badge{display:inline-flex;align-items:center;padding:2px 8px;border-radius:4px;background:rgba(177,50,34,.1);color:var(--terracotta);font-family:var(--mono);font-size:12px;font-weight:700;letter-spacing:.04em;flex-shrink:0}
.starter-time{font-size:13px;color:var(--ink-3);white-space:nowrap}
.starter-rows{display:flex;flex-direction:column;gap:10px}
.starter-row{display:grid;grid-template-columns:46px 1fr;gap:12px;align-items:baseline}
.starter-tag{display:inline-flex;align-items:center;justify-content:center;padding:2px 0;border-radius:4px;font-size:12px;font-weight:700;letter-spacing:.04em;text-align:center}
.starter-tag-q{background:rgba(177,50,34,.1);color:var(--terracotta)}
.starter-tag-a{background:var(--paper-2);color:var(--ink-2);border:1px solid var(--line)}
.starter-tag-go{background:rgba(28,110,104,.11);color:var(--teal)}
.starter-val{font-size:14.5px;color:var(--ink-2);line-height:1.7}
.starter-val-q{font-family:var(--display);font-size:16px;font-weight:700;color:var(--ink)}
.starter-val a{color:var(--teal);font-weight:600;text-decoration:none;border-bottom:1px solid var(--line-2)}
.starter-val a:hover{border-bottom-color:var(--teal)}
.starter-meta{font-size:13px;color:var(--ink-3)}
.starter-seg{display:inline-block;margin-left:4px;font-size:13px;font-weight:600}
.starter-conn{display:flex;align-items:center;justify-content:center;gap:8px;padding:10px 0;color:var(--terracotta);font-size:13px;font-weight:600;position:relative}
.starter-conn::before{content:"";position:absolute;top:0;bottom:0;left:28px;width:1px;border-left:1.5px dashed rgba(177,50,34,.35)}
.starter-conn span{position:relative;display:inline-flex;align-items:center;gap:6px;padding:2px 10px;border-radius:999px;background:var(--paper-2);border:1px solid var(--line);color:var(--ink-3);font-size:12.5px;font-weight:500}
.starter-conn i{font-style:normal;color:var(--terracotta);font-weight:700}
.axis-pill{display:inline-flex;align-items:center;justify-content:center;padding:2px 8px;border-radius:4px;font-size:12px;font-weight:700;line-height:1.4;letter-spacing:.04em;flex-shrink:0}
.axis-dao{background:rgba(28,110,104,.11);color:var(--teal)}
.axis-ren{background:rgba(177,50,34,.1);color:var(--terracotta)}
.axis-lu{background:rgba(122,92,38,.12);color:#7a5c26}
.lookup-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.lookup-card{background:#fff;border:1px solid var(--line);border-radius:6px;padding:16px;display:flex;flex-direction:column;justify-content:space-between;gap:12px}
.lookup-top{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.lookup-q{font-family:var(--display);font-size:16px;font-weight:700;color:var(--ink);line-height:1.4}
.lookup-tip{font-size:13.5px;color:var(--ink-2);line-height:1.65;margin-top:8px}
.lookup-foot{display:flex;align-items:center;justify-content:space-between;gap:8px;padding-top:10px;border-top:1px solid var(--line);font-size:13px}
.lookup-work{color:var(--ink-3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lookup-foot a{color:var(--teal);font-weight:600;text-decoration:none;flex-shrink:0}
.lookup-foot a:hover{text-decoration:underline}
.map-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:16px;align-items:stretch}
.map-col{background:#fff;border:1px solid var(--line);border-radius:6px;padding:16px}
.map-col-hd{display:flex;align-items:center;justify-content:space-between;gap:8px;padding-bottom:10px;margin-bottom:10px;border-bottom:1px solid var(--line)}
.map-col-title{display:flex;align-items:center;gap:8px;font-family:var(--display);font-size:17px;font-weight:700;color:var(--ink)}
.map-col-cnt{font-family:var(--mono);font-size:12.5px;color:var(--ink-3)}
.map-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.map-item{padding-bottom:10px;border-bottom:1px dashed var(--line)}
.map-item:last-child{padding-bottom:0;border-bottom:none}
.map-item-top{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.map-item a{font-size:14.5px;font-weight:600;color:var(--ink);text-decoration:none;line-height:1.45}
.map-item a:hover{color:var(--teal);text-decoration:underline}
.map-badge{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:3px;background:rgba(177,50,34,.1);color:var(--terracotta);font-size:11.5px;font-weight:700;vertical-align:1px}
.map-no{font-family:var(--mono);font-size:12px;color:var(--ink-3);flex-shrink:0}
.map-note{font-size:13px;color:var(--ink-3);line-height:1.55;margin-top:3px}
.anti-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:16px}
.anti-card{background:var(--paper-2);border:1px solid var(--line);border-radius:6px;padding:14px 16px}
.anti-card h3{font-family:var(--display);font-size:15px;font-weight:700;color:var(--ink);margin:0 0 6px}
.anti-card p{font-size:13.5px;color:var(--ink-2);line-height:1.65;margin:0}
@media (max-width:960px){
  .lookup-grid{grid-template-columns:repeat(2,1fr)}
  .map-grid{grid-template-columns:1fr}
  .anti-grid{grid-template-columns:1fr}
}
@media (max-width:600px){
  .lookup-grid{grid-template-columns:1fr}
  .starter-rung{padding:15px 14px}
  .starter-rung-hd{flex-wrap:wrap;gap:6px}
  .starter-row{grid-template-columns:42px 1fr;gap:8px}
  .starter-conn::before{left:20px}
}
</style>"""


def starter_section():
    """板块 2：新手入门 · 3 步因果阶梯（4 篇 1 小时）。"""
    return """<section class="guide-sec" id="starter">
<h2>新手入门 · 3 步因果阶梯（4 篇 1 小时）</h2>
<p class="desc">顺着「分清敌友 → 逆风扎根 → 抓准关键」一层一层往下走，每步先看问题、再拿答案、最后按走法翻原文。</p>
<div class="starter-ladder">
<article class="starter-rung">
<div class="starter-rung-hd">
<h3 class="starter-rung-title"><span class="starter-badge">第一步</span>分清敌友</h3>
<span class="starter-time">约 10 分钟</span>
</div>
<div class="starter-rows">
<div class="starter-row"><span class="starter-tag starter-tag-q">问</span><div class="starter-val starter-val-q">「谁是真朋友、谁是真敌人？」</div></div>
<div class="starter-row"><span class="starter-tag starter-tag-a">答</span><div class="starter-val">看经济地位与真实处境，不听口号。</div></div>
<div class="starter-row"><span class="starter-tag starter-tag-go">走法</span><div class="starter-val">先读 <a href="works/v1-001.html">《中国社会各阶级的分析》</a><span class="starter-meta">（约 10 分钟，核心段 <a class="starter-seg" href="works/v1-001.html#p2">第 2 段 ↗</a>）</span></div></div>
</div>
</article>

<div class="starter-conn" aria-hidden="true"><span><i>↓</i> 敌友分清了，接着解决逆风怎么活下来</span></div>

<article class="starter-rung">
<div class="starter-rung-hd">
<h3 class="starter-rung-title"><span class="starter-badge">第二步</span>逆风扎根</h3>
<span class="starter-time">约 29 分钟</span>
</div>
<div class="starter-rows">
<div class="starter-row"><span class="starter-tag starter-tag-q">问</span><div class="starter-val starter-val-q">「四面受敌、资源极少，怎么活下来、怎么变大？」</div></div>
<div class="starter-row"><span class="starter-tag starter-tag-a">答</span><div class="starter-val">先查实际、不迷信本本，在薄弱处扎根。</div></div>
<div class="starter-row"><span class="starter-tag starter-tag-go">走法</span><div class="starter-val">接读 <a href="works/v1-007.html">《反对本本主义》</a><span class="starter-meta">（约 12 分钟，<a class="starter-seg" href="works/v1-007.html#p10">第 10 段 ↗</a>）</span> + <a href="works/v1-006.html">《星星之火，可以燎原》</a><span class="starter-meta">（约 17 分钟，<a class="starter-seg" href="works/v1-006.html#p4">第 4 段 ↗</a>）</span></div></div>
</div>
</article>

<div class="starter-conn" aria-hidden="true"><span><i>↓</i> 站稳脚跟了，再把方法论与关键矛盾抓准</span></div>

<article class="starter-rung">
<div class="starter-rung-hd">
<h3 class="starter-rung-title"><span class="starter-badge">第三步</span>抓准关键</h3>
<span class="starter-time">约 25 分钟 + 进阶</span>
</div>
<div class="starter-rows">
<div class="starter-row"><span class="starter-tag starter-tag-q">问</span><div class="starter-val starter-val-q">「局势千头万绪，怎么不乱阵脚？」</div></div>
<div class="starter-row"><span class="starter-tag starter-tag-a">答</span><div class="starter-val">在实干中验证认识，先抓主要矛盾。</div></div>
<div class="starter-row"><span class="starter-tag starter-tag-go">走法</span><div class="starter-val">再读 <a href="works/v1-017.html">《实践论》</a><span class="starter-meta">（约 25 分钟，<a class="starter-seg" href="works/v1-017.html#p4">第 4 段 ↗</a>）</span>；读完这 4 篇（约 1 小时）有手感后，再进阶啃 <a href="works/v1-018.html">《矛盾论》</a> 与 <a href="works/v1-013.html">《中国革命战争的战略问题》</a>。</div></div>
</div>
</article>
</div>
</section>"""


def lookup_section():
    """板块 3：遇事翻哪篇 · 6 个现实卡点速查。"""
    return """<section class="guide-sec" id="lookup">
<h2>遇事翻哪篇 · 6 个现实卡点速查</h2>
<p class="desc">带着眼前的难题对号入座：每张卡给一句极简心法，直达对应原文段号核对。</p>
<div class="lookup-grid">
<article class="lookup-card">
<div>
<div class="lookup-top"><h3 class="lookup-q">分不清谁真站你这边，谁在说漂亮话</h3><span class="axis-pill axis-ren">人</span></div>
<p class="lookup-tip">别只听口号，看一个人的真实利益与处境，才分得清真朋友和真敌人。</p>
</div>
<div class="lookup-foot"><span class="lookup-work">《中国社会各阶级的分析》</span><a href="works/v1-001.html#p2">第 2 段 ↗</a></div>
</article>

<article class="lookup-card">
<div>
<div class="lookup-top"><h3 class="lookup-q">听了一堆意见，还是不敢拍板</h3><span class="axis-pill axis-dao">道</span></div>
<p class="lookup-tip">离开现场的争论都是空转，亲自查清一手事实再开口，没有调查就没有发言权。</p>
</div>
<div class="lookup-foot"><span class="lookup-work">《反对本本主义》</span><a href="works/v1-007.html#p15">第 15 段 ↗</a></div>
</article>

<article class="lookup-card">
<div>
<div class="lookup-top"><h3 class="lookup-q">事多到炸，处处救火却没进展</h3><span class="axis-pill axis-dao">道</span></div>
<p class="lookup-tip">别平均用力，先揪出那个牵一发而动全身的主要矛盾，其余问题顺势而解。</p>
</div>
<div class="lookup-foot"><span class="lookup-work">《矛盾论》</span><a href="works/v1-018.html#p65">第 65 段 ↗</a></div>
</article>

<article class="lookup-card">
<div>
<div class="lookup-top"><h3 class="lookup-q">低谷期看不到希望，士气快散了</h3><span class="axis-pill axis-lu">路</span></div>
<p class="lookup-tip">别被眼下惨淡吓住，把现象当入门向导，盯紧底层力量正在往哪边涨。</p>
</div>
<div class="lookup-foot"><span class="lookup-work">《星星之火，可以燎原》</span><a href="works/v1-006.html#p4">第 4 段 ↗</a></div>
</article>

<article class="lookup-card">
<div>
<div class="lookup-top"><h3 class="lookup-q">想做事却推不动，大家不买账</h3><span class="axis-pill axis-ren">人</span></div>
<p class="lookup-tip">先解决大家最切身的难处，过河必先解决桥和船，动员和执行才真有效。</p>
</div>
<div class="lookup-foot"><span class="lookup-work">《关心群众生活，注意工作方法》</span><a href="works/v1-011.html#p10">第 10 段 ↗</a></div>
</article>

<article class="lookup-card">
<div>
<div class="lookup-top"><h3 class="lookup-q">以弱对强，正面硬拼肯定吃亏</h3><span class="axis-pill axis-lu">路</span></div>
<p class="lookup-tip">不做消极死守，以积极防御为反攻铺路，集中优势兵力各个击破。</p>
</div>
<div class="lookup-foot"><span class="lookup-work">《中国革命战争的战略问题》</span><a href="works/v1-013.html#p113">第 113 段 ↗</a></div>
</article>
</div>
</section>"""


def map18_section():
    """板块 4：18 篇全景地图 · 按四组主题归位 + 3 条防劝退心法。"""
    return """<section class="guide-sec" id="map18">
<h2>18 篇全景地图 · 按四组主题归位</h2>
<p class="desc">第一卷全部 18 篇都在这里：按「看清人 / 找对路 / 带好队 / 练内功」四组归类，标出新手入门 4 篇，随时按需翻读。</p>
<div class="map-grid">
<div class="map-col">
<div class="map-col-hd"><div class="map-col-title"><span class="axis-pill axis-ren">01</span>看清人</div><span class="map-col-cnt">4 篇</span></div>
<ul class="map-list">
<li class="map-item"><div class="map-item-top"><a href="works/v1-001.html">中国社会各阶级的分析<span class="map-badge">入门</span></a><span class="map-no">001</span></div><div class="map-note">分清敌友是革命的首要问题。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-002.html">湖南农民运动考察报告</a><span class="map-no">002</span></div><div class="map-note">看见农民主力军的真实力量。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-009.html">怎样分析农村阶级</a><span class="map-no">009</span></div><div class="map-note">土地革命中划清成分的实操标尺。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-016.html">为争取千百万群众进入抗日民族统一战线而斗争</a><span class="map-no">016</span></div><div class="map-note">把千百万群众真正动员起来。</div></li>
</ul>
</div>

<div class="map-col">
<div class="map-col-hd"><div class="map-col-title"><span class="axis-pill axis-lu">02</span>找对路</div><span class="map-col-cnt">7 篇</span></div>
<ul class="map-list">
<li class="map-item"><div class="map-item-top"><a href="works/v1-003.html">中国的红色政权为什么能够存在？</a><span class="map-no">003</span></div><div class="map-note">白色政权包围中立住脚的五个条件。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-004.html">井冈山的斗争</a><span class="map-no">004</span></div><div class="map-note">工农武装割据的实战复盘。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-006.html">星星之火，可以燎原<span class="map-badge">入门</span></a><span class="map-no">006</span></div><div class="map-note">透过低谷现象看清必然趋势。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-012.html">论反对日本帝国主义的策略</a><span class="map-no">012</span></div><div class="map-note">瓦窑堡报告：建立最广泛统一战线。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-013.html">中国革命战争的战略问题</a><span class="map-no">013</span></div><div class="map-note">弱军以弱胜强的战争规律总复盘。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-014.html">关于蒋介石声明的声明</a><span class="map-no">014</span></div><div class="map-note">西安事变后以斗争促联合的政治交锋。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-015.html">中国共产党在抗日时期的任务</a><span class="map-no">015</span></div><div class="map-note">民族矛盾上升后的战略转向。</div></li>
</ul>
</div>

<div class="map-col">
<div class="map-col-hd"><div class="map-col-title"><span class="axis-pill axis-ren">03</span>带好队</div><span class="map-col-cnt">4 篇</span></div>
<ul class="map-list">
<li class="map-item"><div class="map-item-top"><a href="works/v1-005.html">关于纠正党内的错误思想</a><span class="map-no">005</span></div><div class="map-note">古田会议：思想建党、政治建军。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-008.html">必须注意经济工作</a><span class="map-no">008</span></div><div class="map-note">革命战争离不了扎实的经济基础。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-010.html">我们的经济政策</a><span class="map-no">010</span></div><div class="map-note">苏区农业、手工业与国营合作经济。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-011.html">关心群众生活，注意工作方法</a><span class="map-no">011</span></div><div class="map-note">先解切身难处，过河必先架桥。</div></li>
</ul>
</div>

<div class="map-col">
<div class="map-col-hd"><div class="map-col-title"><span class="axis-pill axis-dao">04</span>练内功</div><span class="map-col-cnt">3 篇</span></div>
<ul class="map-list">
<li class="map-item"><div class="map-item-top"><a href="works/v1-007.html">反对本本主义<span class="map-badge">入门</span></a><span class="map-no">007</span></div><div class="map-note">没有调查，没有发言权。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-017.html">实践论<span class="map-badge">入门</span></a><span class="map-no">017</span></div><div class="map-note">实践是检验真理的唯一标准。</div></li>
<li class="map-item"><div class="map-item-top"><a href="works/v1-018.html">矛盾论</a><span class="map-no">018</span></div><div class="map-note">抓主要矛盾，具体问题具体分析。</div></li>
</ul>
</div>
</div>

<div class="anti-grid" aria-label="3 条防劝退心法">
<div class="anti-card">
<h3>防劝退 01 · 不必从头啃到尾</h3>
<p>按「新手 4 篇 → 遇事翻查 → 补读其余」跳着读，比按目录从第一页硬背有效得多。</p>
</div>
<div class="anti-card">
<h3>防劝退 02 · 遇历史细枝先跳过</h3>
<p>旧军阀、地名和具体战役细节不影响抓方法，先看「他怎么问、怎么拆、怎么定」。</p>
</div>
<div class="anti-card">
<h3>防劝退 03 · 带着自己的难题读</h3>
<p>把「红军 / 对手 / 根据地」换成眼前的「团队 / 竞品 / 业务盘子」，每篇都能读出解法。</p>
</div>
</div>
</section>"""


def build_pyramid():
    td = PYRAMID["topdown"]
    blocks = []
    for i, L in enumerate(td["layers"]):
        if L["a"] == "question":
            blocks.append("""<div class="td-layer">
<div class="td-lv">%s</div>
<div class="td-q">%s</div>
<div class="td-note">%s</div>
</div>""" % (esc(L["level"]), esc(PYRAMID["apex"]["question"]), esc(L["note"])))
        elif L["a"] == "answer":
            inner = """<div class="pyr-apex"><div class="pyr-apex-t">%s</div></div>""" % esc(PYRAMID["apex"]["answer"])
            apex_note = esc(PYRAMID["apex"]["note"])
            blocks.append(layer_block(L["level"], "", inner, apex_note, raw_note=True))
        else:
            blocks.append("""<div class="td-layer-open">
<div class="td-lv">%s</div>
<div class="pyr-branches">%s</div>
<div class="td-note">%s</div>
</div>""" % (esc("第三层"), "".join(branch_card(b, True) for b in PYRAMID["branches"]), esc(L["note"])))
        if i < len(td["layers"]) - 1:
            blocks.append('<div class="td-conn"><span>%s</span></div>' % esc(L.get("conn", "拆开下一层")))
    body = """<div class="wrap" style="padding-top:40px">
<div class="crumb" style="font-size:14px;color:var(--ink-3)"><a href="index.html" style="color:var(--ink-3);text-decoration:none">首页</a> / 怎么读</div>
<h1 style="font-family:var(--display);font-size:30px;font-weight:700">怎么读<span class="lead">%s篇，一个答案</span></h1>
<p style="font-size:15.5px;color:var(--ink-3);margin:10px 0 20px">先看三层总纲摸清全卷骨架，再按新手 4 篇上手或遇事速查，接着浏览 18 篇全景地图，最后用《实践论》四阶段认识回路核对方法。</p>
<nav class="guide-links" aria-label="导读章节"><a href="#top-down">三层总纲</a><a href="#starter">新手入门</a><a href="#lookup">遇事翻哪篇</a><a href="#map18">18 篇地图</a><a href="#shijian">实践论回路</a></nav>
<div id="top-down">%s</div>
%s
%s
%s
%s
</div>""" % (cn_num(NW), "".join(blocks), starter_section(), lookup_section(), map18_section(), shijian_section())
    write("pyramid.html", page("怎么读", body, 0, "pyramid", extra_head=PYRAMID_CSS))

# ---------- 8. 经典语录 ----------
QUOTES_CSS = """<style>
.qt-tags-bar{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 18px}
.qt-tag-btn{padding:4px 11px;border:1px solid var(--line-2);border-radius:999px;background:#fff;color:var(--ink-2);font-size:12.5px;cursor:pointer;transition:all .15s}
.qt-tag-btn:hover{border-color:var(--teal);color:var(--teal)}
.qt-tag-btn.on{background:var(--teal);border-color:var(--teal);color:#fff;font-weight:600}
.qt-tag{cursor:pointer}
.qt-tag:hover{color:var(--teal);text-decoration:underline}
.qcard-acts{flex-wrap:wrap}
</style>"""


def build_quotes():
    """语录页：原文短句的呈现、溯源与本地收藏。
    每条的 text 由 scripts/gen_quotes.py 从 works.json 逐字截取并断言校验，这里只排版。
    para 是 1 基段号（与阅读页 div#pN 一致）；cue 是该段必含的原文片段，
    构建时逐条核对——段号会随数据清理位移，锚词不会，配不上就报错退出。"""
    wmap = {w["id"]: w for w in WORKS}
    cards = []
    tag_counts = collections.OrderedDict()
    for q in QUOTES["items"]:
        paras = wmap[q["wid"]]["paragraphs"]
        n = q["para"]
        if not (0 < n <= len(paras)) or q["cue"] not in paras[n - 1]:
            raise SystemExit("语录锚词失配 %s 第%d段：期望含「%s」，实际「%s」"
                             % (q["wid"], n, q["cue"], (paras[n - 1] if 0 < n <= len(paras) else "")[:40]))
        tag_counts[q["tag"]] = tag_counts.get(q["tag"], 0) + 1
        cards.append("""<figure class="qt" data-id="%s" data-tag="%s">
<button class="fav" type="button" data-id="%s" aria-pressed="false" aria-label="收藏这条语录"><svg viewBox="0 0 20 20" width="17" height="17" aria-hidden="true"><path d="M5.5 3.5h9v13l-4.5-3.2-4.5 3.2z"/></svg></button>
<div class="qt-tag" role="button" tabindex="0" title="按此主题筛选">%s</div>
<blockquote class="qt-t" tabindex="0" role="button">%s</blockquote>
<figcaption class="qt-src">《%s》 · <a href="works/%s.html#p%d">第 %d 段 ↗</a></figcaption>
</figure>""" % (q["id"], esc(q["tag"]), q["id"], esc(q["tag"]), esc(q["text"]), esc(q["work"]), q["wid"], n, n))
    tag_btns = ['<button type="button" class="qt-tag-btn on" data-tag="all" aria-pressed="true">全部主题</button>']
    for tg, cnt in tag_counts.items():
        tag_btns.append('<button type="button" class="qt-tag-btn" data-tag="%s" aria-pressed="false">%s %d</button>' % (esc(tg), esc(tg), cnt))
    q0 = QUOTES["items"][0]
    body = """<div class="wrap quotations">
<header class="front plum"><div class="crumb"><a href="index.html">首页</a> / 摘金句</div>
<h1>摘金句</h1>
<p>全卷 %d 句逐字原文。点句子生成分享卡片，点段号回原文。</p></header>
<div class="quote-desk">
<div class="qstudio" id="qstudio">
<figure class="qcard-prev" id="qcard-prev"><blockquote id="qcard-tx">「%s」</blockquote><footer><span id="qcard-src">《%s》 第 %d 段</span><span>毛选书屋 · 卷一</span></footer></figure>
<div class="qcard-acts">
<button type="button" class="qcopy" id="qcard-copy">复制当前句</button>
<button type="button" class="qcopy" id="qcard-theme">切换深松绿 / 宣纸白</button>
<button type="button" class="qcopy qcopy-pri" id="qcard-png" data-umami-event="quote-export-png">导出高清 PNG 卡片</button>
</div><button id="return-quote" hidden>返回所选句子 ↓</button></div>
<section><div class="qt-bar">
<button class="qv on" type="button" data-v="all">全部 <span>%d</span></button>
<button class="qv" type="button" data-v="fav">收藏 <span id="favn">0</span></button>
<button class="qcopy" type="button" id="qcopy" data-umami-event="quote-copy">复制收藏</button>
</div>
<div class="qt-tags-bar" id="qt-tags-bar" role="group" aria-label="按主题筛选金句">%s</div>
<div class="qt-list" id="qtlist">%s</div>
<div class="qt-empty" id="qtempty" hidden>还没有收藏。点每句话右上角的书签，这里就会留下它。</div>
<p class="qt-note">收藏仅保存在本机浏览器中，可随时复制或导出分享卡。</p></section></div>
</div>
<script>(function(){
var cur={t:%s,w:%s,p:%d};
var box=document.getElementById('qcard-prev'),tx=document.getElementById('qcard-tx'),src=document.getElementById('qcard-src');
var copyCurBtn=document.getElementById('qcard-copy');
var activeTag='all';
var tagBtns=document.querySelectorAll('.qt-tag-btn');
function paint(){tx.textContent='「'+cur.t+'」';src.textContent='《'+cur.w+'》 第 '+cur.p+' 段';}
function setTag(tg){
  activeTag=(tg===activeTag&&tg!=='all')?'all':tg;
  tagBtns.forEach(function(b){var on=b.getAttribute('data-tag')===activeTag;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on?'true':'false');});
  document.querySelectorAll('#qtlist .qt').forEach(function(fig){
    fig.hidden=(activeTag!=='all'&&fig.getAttribute('data-tag')!==activeTag);
  });
}
tagBtns.forEach(function(b){b.addEventListener('click',function(){setTag(b.getAttribute('data-tag'));});});
document.getElementById('qtlist').addEventListener('click',function(e){
  var tgEl=e.target.closest('.qt-tag');
  if(tgEl){var figT=tgEl.closest('.qt');if(figT) setTag(figT.getAttribute('data-tag'));return;}
  if(e.target.closest('a,button'))return;
  var fig=e.target.closest('.qt');if(!fig)return;
  var qt=fig.querySelector('.qt-t'),a=fig.querySelector('.qt-src a');if(!qt)return;
  cur.t=qt.textContent.trim();
  cur.w=fig.querySelector('.qt-src').textContent.split('·')[0].trim().slice(1,-1);
  var m=a&&a.textContent.match(/\\d+/);cur.p=m?+m[0]:1;paint();
  document.querySelector('.qt.selected')?.classList.remove('selected');
  fig.classList.add('selected');
  if(matchMedia('(max-width:900px)').matches) document.getElementById('qstudio').scrollIntoView({block:'start'});
});
if(copyCurBtn){
  copyCurBtn.addEventListener('click',function(){
    var text='「'+cur.t+'」\\n——《'+cur.w+'》第 '+cur.p+' 段';
    function done(){var old=copyCurBtn.textContent;copyCurBtn.textContent='已复制';setTimeout(function(){copyCurBtn.textContent=old;},1600);}
    function fb(){var ta=document.createElement('textarea');ta.value=text;ta.style.position='fixed';ta.style.top='-1000px';document.body.appendChild(ta);ta.select();try{document.execCommand('copy');done();}catch(e){}document.body.removeChild(ta);}
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(text).then(done,fb);}else{fb();}
  });
}
document.getElementById('qcard-theme').addEventListener('click',function(){box.classList.toggle('is-paper');});
document.getElementById('qcard-png').addEventListener('click',function(){var paper=box.classList.contains('is-paper');var bg=paper?'#FAF8F3':'#18373d',fg=paper?'#1C1B19':'#F2EFE8',ln=paper?'#C5BFB1':'rgba(242,239,232,0.28)',acc=paper?'#af3526':'#E8B878';var W=1200,px=88,py=86,mw=W-px*2,lh=62,f='36px \"Kaiti SC\",\"STKaiti\",\"KaiTi\",\"Microsoft YaHei\",serif';var tctx=document.createElement('canvas').getContext('2d');tctx.font=f;var lines=[],line='';Array.from('「'+cur.t+'」').forEach(function(ch){if(tctx.measureText(line+ch).width>mw&&line){lines.push(line);line=ch;}else line+=ch;});if(line)lines.push(line);var H=Math.max(520,py*2+lines.length*lh+130);var c=document.createElement('canvas');c.width=W;c.height=H;var ctx=c.getContext('2d');ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);ctx.strokeStyle=ln;ctx.lineWidth=2;ctx.strokeRect(28,28,W-56,H-56);ctx.fillStyle=acc;ctx.fillRect(px,py-18,48,4);ctx.fillStyle=fg;ctx.font=f;ctx.textBaseline='top';lines.forEach(function(s,i){ctx.fillText(s,px,py+14+i*lh);});var fy=H-py-44;ctx.strokeStyle=ln;ctx.beginPath();ctx.moveTo(px,fy-22);ctx.lineTo(W-px,fy-22);ctx.stroke();ctx.fillStyle=fg;ctx.font='600 22px \"PingFang SC\",\"Microsoft YaHei\",sans-serif';ctx.fillText('《'+cur.w+'》 第 '+cur.p+' 段',px,fy);ctx.textAlign='right';ctx.font='18px monospace';ctx.fillText('毛选书屋 · 卷一',W-px,fy+3);var a=document.createElement('a');a.href=c.toDataURL('image/png');a.download='毛选书屋-'+cur.w+'-p'+cur.p+'.png';a.click();});
})();</script>""" % (len(QUOTES["items"]), esc(q0["text"]), esc(q0["work"]), q0["para"], len(QUOTES["items"]), "".join(tag_btns), "".join(cards), json.dumps(q0["text"], ensure_ascii=False), json.dumps(q0["work"], ensure_ascii=False), q0["para"])
    write("quotes.html", page("摘金句", body, 0, "quotes", extra_head=QUOTES_CSS))

# ---------- 9. 检索页 ----------
def build_search():
    index = []
    for w in WORKS:
        path = "works/%s.html" % w["id"]
        index.append({"w": w["title"], "p": "篇名", "u": path, "t": w["title"]})
        for i, p in enumerate(w["paragraphs"], 1):
            index.append({"w": w["title"], "p": f"原文 · 第 {i} 段", "u": f"{path}#p{i}", "t": p})
        for n, text in parse_notes(w["notes"]).items():
            index.append({"w": w["title"], "p": f"注释 · 第 {n} 条", "u": f"{path}#n{n}", "t": text})
    body = """<div class="narrow" style="padding-top:40px">
<h1 style="font-family:var(--display);font-size:30px;font-weight:700">全文检索</h1>
<p style="font-size:15.5px;color:var(--ink-3);margin:10px 0 4px">可搜篇名、正文与原版注释（共 %s 段、%s 条注）。</p>
<input class="search-input" aria-label="检索关键词" id="sq" type="search" placeholder="输入关键词，如：实践、矛盾、调查、集中兵力……" autofocus>
<div id="scope" role="group" aria-label="筛选搜索结果"><button aria-pressed="true">全部</button><button>篇名</button><button>原文</button><button>注释</button></div>
<div class="search-hint" id="hint" aria-live="polite"></div>
<div id="results"></div>
</div>""" % ("{:,}".format(sum(len(w["paragraphs"]) for w in WORKS)), TOTAL_NOTES)
    body += '<script>window.__INDEX__=%s;</script>' % json.dumps(index, ensure_ascii=False)
    write("search.html", page("全文检索", body, 0, "search"))

# ---------- 9. app.js ----------
APP_JS = r"""
(function(){
  var $ = function(s){ return document.querySelector(s); };
  document.addEventListener('keydown', function(e){
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest('input,textarea,dialog')) {
      e.preventDefault();
      if (document.body.classList.contains('focused')) $('#focus').click();
      q.focus();
    }
  });
  // 窄屏导航常驻顶栏第二排，不再折叠，这里无需脚本开合
  // 顶栏检索 → 跳检索页（data-root 带出相对层级，深度 1 的页面才不会指到 works/search.html）
  var q = document.getElementById('q');
  if (q) {
    q.addEventListener('keydown', function(e){
      if (!e.isComposing && e.key === 'Enter' && q.value.trim()) {
        var root = q.getAttribute('data-root') || '';
        location.href = root + 'search.html?q=' + encodeURIComponent(q.value.trim());
      }
    });
  }
  document.querySelectorAll('.ticks button').forEach(button=>{
    button.onclick = ()=>{
      for (const item of button.parentElement.children) {
        item.setAttribute('aria-pressed',item===button);
        document.getElementById(item.getAttribute('aria-controls')).hidden = item!==button;
      }
    };
  });
  // 今日一篇（带一句话入坑看点 + 换一篇）
  var today = document.getElementById('today');
  if (today && window.__TODAY__) {
    var ws = window.__TODAY__;
    var curIdx = Math.floor(Math.random() * ws.length);
    function paintToday(i){
      var w = ws[i];
      today.innerHTML = '<a class="t" href="' + w.u + '">' + w.t + '</a>' +
        '<div class="m">' + w.d + ' · ' + w.c.toLocaleString() + ' 字 · 约 ' + w.r + '</div>' +
        '<p>' + w.h + '</p><a class="begin" href="' + w.u + '">开始阅读　→</a>';
    }
    paintToday(curIdx);
    var shuf = document.getElementById('today-shuffle');
    if (shuf) shuf.addEventListener('click', function(){
      curIdx = (curIdx + 1 + Math.floor(Math.random() * (ws.length - 1))) % ws.length;
      paintToday(curIdx);
    });
  }
  // 检索
  var sq = document.getElementById('sq');
  if (sq && window.__INDEX__) {
    var idx = window.__INDEX__, out = $('#results'), hint = $('#hint');
    let scope = '全部', limit = 40;
    const more = document.createElement('button');
    more.id = 'more-results';
    more.hidden = true;
    more.textContent = '查看更多';
    out.after(more);
    more.onclick = () => {limit += 40; run(sq.value.trim());};
    $('#scope').onclick = e => {
      if (!e.target.matches('button')) return;
      scope = e.target.textContent;
      for (const b of $('#scope').children) b.setAttribute('aria-pressed', b===e.target);
      limit = 40;
      run(sq.value.trim());
    };
    var pre = new URLSearchParams(location.search).get('q');
    if (pre) { sq.value = pre; run(pre); }
    var timer = null;
    sq.addEventListener('input', function(){
      clearTimeout(timer);
      timer = setTimeout(function(){ limit = 40; run(sq.value.trim()); }, 120);
    });
    function esc(s){ var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
    function run(kw) {
      more.hidden = true;
      if (!kw) { out.innerHTML = ''; hint.textContent = ''; return; }
      var hits = [];
      for (var i = 0; i < idx.length; i++) {
        var it = idx[i];
        if (scope!=='全部' && !it.p.startsWith(scope)) continue;
        var at = it.t.indexOf(kw);
        if (at >= 0) {
          var s = Math.max(0, at - 30), e = Math.min(it.t.length, at + kw.length + 40);
          var snip = (s>0?'……':'') + it.t.slice(s, e) + (e<it.t.length?'……':'');
          hits.push({w: it.w, p: it.p, u: it.u, snip: snip});
        }
      }
      hits.sort((a,b)=>Number(b.p==='篇名')-Number(a.p==='篇名'));
      hint.textContent = '命中 ' + hits.length + ' 条';
      more.hidden = hits.length <= limit;
      out.innerHTML = hits.slice(0,limit).map(function(h){
        var snip = esc(h.snip);
        var mk = esc(kw);
        var at = h.snip.indexOf(kw);
        if (at >= 0) snip = esc(h.snip.slice(0, at)) + '<em>' + mk + '</em>' + esc(h.snip.slice(at + kw.length));
        return '<a class="result" href="' + h.u + '"><div class="rw">' + esc(h.w) + ' · ' + h.p + '</div><div class="rt">' + snip + '</div></a>';
      }).join('') || '<div class="result-empty">未找到相关内容，换个词试试，或去<a href="concepts.html" style="color:var(--teal)">查百科</a>按主题浏览。</div>';
    }
  }
  // 矛盾论工具
  if (window.__TOOL__) {
    var scenes = window.__TOOL__, tabs = document.getElementById('tabs'), stage = document.getElementById('scene'), ex = document.getElementById('explain');
    function esc(s){ var d = document.createElement('div'); d.textContent = (s == null ? '' : s); return d.innerHTML; }
    // 阶段文案里要挂脚注时，scene.fn 给注号，跳页末「注 1 / 注 2」
    function fnRef(s) {
      if (!s.fn) return '';
      var n = esc(s.fn);
      return ' <a class="fn-ref" href="#fn' + n + '" title="见注 ' + n + '">注 ' + n + '</a>';
    }
    function render(i) {
      var s = scenes[i];
      // 按 group 分块：每块＝组名 + 该组按钮。之前把组名与按钮平铺在同一层，
      // flex 折行时组名会和上一组按钮混排（「《矛盾论》原例」飘到中国阶段按钮右边）
      var groups = [], idx = {}, tb = [];
      scenes.forEach(function(x, j){
        if (!(x.group in idx)) { idx[x.group] = groups.length; groups.push({ name: x.group, items: [] }); }
        groups[idx[x.group]].items.push({ scene: x, i: j });
      });
      tb = groups.map(function(g){
        return '<span class="tool-tab-group"><span class="tool-tab-grp">' + esc(g.name) + '</span>'
          + g.items.map(function(o){
              return '<button type="button" data-i="' + o.i + '" class="tool-tab' + (o.i === i ? ' on' : '') + '">' + esc(o.scene.name) + '</button>';
            }).join('') + '</span>';
      });
      tabs.innerHTML = tb.join('');
      Array.prototype.forEach.call(tabs.querySelectorAll('button'), function(b){
        b.addEventListener('click', function(){ render(+b.getAttribute('data-i')); tabs.querySelector('.on').focus({preventScroll:true}); });
      });
      var sideChips = s.sides.map(function(x){
        var m = s.aspectMain && x === s.aspectMain;
        return '<span class="md-chip' + (m ? ' md-chip-main' : '') + '">' + esc(x) + (m ? '<em>矛盾主要方面</em>' : '') + '</span>';
      }).join('<span class="md-vs">对</span>');
      // 原文举的例子单独成行，用原文的年份写法（「一八四○」），不换成通行纪年
      var egs = (s.egs && s.egs.length)
        ? '<div class="md-egs"><span class="lb">原文举的例子</span>' +
          s.egs.map(function(x){ return '<span class="eg">' + esc(x) + '</span>'; }).join('') + '</div>'
        : '';
      // 原文没逐条列次要矛盾的那几格，就空着并说明；不拿史学叙述来填空
      var secBox = s.secondary.length
        ? '<div class="md-sec">' + s.secondary.map(function(x){
            return '<div class="md-sec-card">' + esc(x) + '</div>';
          }).join('') + '</div>' +
          '<div class="md-sec-note">' + esc(s.secnote || '次要矛盾 · 被主要矛盾规定和影响，随阶段相互转化') + '</div>'
        : '<div class="md-sec md-sec-empty"><div class="md-sec-hd">次要矛盾 · 原文未逐条列出</div>' +
          '<div class="md-sec-tx">' + esc(s.secnote || '') + '</div></div>';
      stage.innerHTML =
        '<div class="md-phase">' + esc(s.phase) + '</div>' +
        '<div class="md-grid">' +
          '<div class="md-main">' +
            '<div class="md-tag">' + esc(s.tag || '主要矛盾 · 现阶段谁说话算数') + '</div>' +
            '<div class="md-title">' + esc(s.main) + '</div>' +
            '<div class="md-sides">矛盾双方　' + sideChips + '</div>' +
            egs +
          '</div>' +
          secBox +
        '</div>' +
        '<div class="tool-change"><b>变的是什么</b>' + esc(s.change) + fnRef(s) + '</div>';
      ex.innerHTML = '<b>读法</b>　' + esc(s.note);
      syncQuotes(s.key);
    }
    // 阶段 ↔ 原文依据联动：只显示当前这一格对应的原文依据，去掉满屏压暗卡片的视觉干扰
    function syncQuotes(key) {
      var box = document.getElementById('yuju');
      if (!box) return;
      var n = 0;
      Array.prototype.forEach.call(box.querySelectorAll('.yj-q'), function(q){
        var hit = (q.getAttribute('data-for') || '').split(',').indexOf(key) >= 0;
        q.hidden = !hit;
        q.classList.toggle('on', hit);
        if (hit) n++;
      });
      var cap = document.getElementById('yuju-cap');
      if (cap) cap.textContent = '已筛出对应原文 ' + n + ' 段，点段号回原文核对。';
    }
    var start = 0, hashKey = (location.hash || '').replace('#', '');
    if (hashKey) {
      scenes.forEach(function(x, j){ if (x.key === hashKey) start = j; });
    }
    render(start);
  }

  // 原版注释：点正文里的〔N〕就地展开那条注释，不跳页底。
  // 不用 href 的原因：注释区默认折叠，跳过去也可能是收着的；就地弹更好读。
  (function(){
    var pop = null, opener, openedAt;
    function close(){ if (pop) { pop.parentNode.removeChild(pop); pop = null; } }
    document.addEventListener('click', function(e){
      var a = e.target && e.target.closest ? e.target.closest('.nref a') : null;
      if (!a) { if (!pop || !pop.contains(e.target)) close(); return; }
      e.preventDefault();
      var src = document.getElementById(a.getAttribute('data-note') || '');
      if (!src) return;
      var tx = src.querySelector('.note-tx');
      if (!tx) return;
      close();
      var box = document.createElement('div');
      box.className = 'note-pop';
      box.tabIndex = -1;
      box.setAttribute('role','note');
      var head = document.createElement('b');
      head.textContent = '注释 ' + a.textContent;
      var bodyT = document.createElement('div');
      bodyT.textContent = tx.textContent;
      box.appendChild(head);
      box.appendChild(bodyT);
      document.body.appendChild(box);
      opener = a;
      openedAt = window.scrollY;
      pop = box;
      box.focus({preventScroll:true});

      var r = a.getBoundingClientRect();
      var w = Math.min(380, window.innerWidth - 32);
      box.style.width = w + 'px';
      // fixed 定位，全部用视口坐标；滚动即关闭，不必换算 scrollY
      var left = r.left - 16;
      if (left + w > window.innerWidth - 16) left = window.innerWidth - w - 16;
      box.style.left = Math.max(12, left) + 'px';
      box.style.maxHeight = Math.max(100, Math.min(window.innerHeight*.46, Math.max(r.top,window.innerHeight-r.bottom)-24))+'px';
      if (r.top > window.innerHeight/2) {
        box.style.top = 'auto';
        box.style.bottom = (window.innerHeight - r.top + 8) + 'px';
      } else {
        box.style.top = (r.bottom + 8) + 'px';
      }
    });
    document.addEventListener('keydown', function(e){ if (pop && e.key === 'Escape') { close(); opener.focus({preventScroll:true}); } });
    window.addEventListener('scroll', ()=>{if(pop && Math.abs(window.scrollY-openedAt)>3) close();}, { passive: true });
  })();

  // 经典语录：本地收藏。只存 id，不存原文；localStorage 不可用时只在本次会话内有效。
  (function(){
    var list = document.getElementById('qtlist');
    if (!list) return;
    var KEY = 'maokb.fav.v1';
    var btns = [].slice.call(document.querySelectorAll('.fav'));
    var tabs = [].slice.call(document.querySelectorAll('.qv'));
    var countEl = document.getElementById('favn');
    var copyBtn = document.getElementById('qcopy');
    var emptyEl = document.getElementById('qtempty');
    var tab = 'all';

    var favs = (function(){
      try {
        var s = JSON.parse(localStorage.getItem(KEY) || '[]');
        return Array.isArray(s) ? s : [];
      } catch (e) { return []; }
    })();

    function save(){
      try { localStorage.setItem(KEY, JSON.stringify(favs)); } catch (e) {}
    }

    function paint(){
      btns.forEach(function(b){
        var on = favs.indexOf(b.getAttribute('data-id')) >= 0;
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        if (b.parentNode) b.parentNode.classList.toggle('on', on);
      });
      tabs.forEach(t=>t.setAttribute('aria-pressed',t.dataset.v===tab));
      if (countEl) countEl.textContent = favs.length;
      if (copyBtn) copyBtn.disabled = favs.length === 0;
      list.classList.toggle('only-fav', tab === 'fav');
      if (emptyEl) emptyEl.hidden = !(tab === 'fav' && favs.length === 0);
    }

    tabs.forEach(function(t){
      t.addEventListener('click', function(){
        tab = t.getAttribute('data-v');
        tabs.forEach(function(x){ x.classList.toggle('on', x === t); });
        paint();
      });
    });

    list.addEventListener('click', function(e){
      var b = e.target && e.target.closest ? e.target.closest('.fav') : null;
      if (!b) return;
      var id = b.getAttribute('data-id');
      var i = favs.indexOf(id);
      if (i >= 0) favs.splice(i, 1); else favs.push(id);
      save();
      paint();
    });

    // 收藏要能带走：拼成纯文本，附上可点的原文链接
    if (copyBtn) copyBtn.addEventListener('click', function(){
      var out = [];
      favs.forEach(function(id){
        var fig = list.querySelector('.qt[data-id="' + id + '"]');
        if (!fig) return;
        var t = fig.querySelector('.qt-t');
        var src = fig.querySelector('.qt-src');
        var a = src ? src.querySelector('a') : null;
        var meta = src ? src.textContent.replace(/↗/g, '').replace(/\s+/g, ' ').trim() : '';
        out.push('「' + (t ? t.textContent.trim() : '') + '」\n——' + meta + (a ? '\n' + a.href : ''));
      });
      var text = out.join('\n\n');
      function fallback(){
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.top = '-1000px';
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); done(); } catch (e) {}
        document.body.removeChild(ta);
      }
      function done(){
        var old = copyBtn.textContent;
        copyBtn.textContent = '已复制 ' + favs.length + ' 句';
        setTimeout(function(){ copyBtn.textContent = old; }, 1800);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, fallback);
      } else { fallback(); }
    });

    paint();
  })();

  document.querySelectorAll('.qt-t').forEach(function(el){
    el.addEventListener('keydown', function(e){
      if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); el.click(); $('#qcard-theme').focus({preventScroll:true}); }
    });
  });

  if($('#qtlist')){
    const back=$('#return-quote');
    $('#qtlist').addEventListener('click',()=>{
      back.hidden=!$('.qt.selected')?.offsetHeight;
    });
    back.onclick=()=>{
      const selected=$('.qt.selected .qt-t');
      if(selected){
        selected.scrollIntoView({block:'center'});
        selected.focus({preventScroll:true});
      }
    };
    document.querySelectorAll('.qv').forEach(btn=>btn.addEventListener('click',()=>{back.hidden=true}));
  }

  const dialog = $('#reader');
  if (dialog) {
    const list = $('#paragraphs'), panel = $('#layout'), article = $('.article');
    const paras = Array.from(article.children);
    const outline = $('.outline'), toggle = $('#outline-toggle'), links = $('.outline-list');
    const sections = Array.from(links.children, link=>({
      link, target:document.getElementById(link.hash.slice(1))
    }));
    let active;
    function revealActive(){
      if (!active || !links.clientHeight) return;
      const item = active.getBoundingClientRect(), box = links.getBoundingClientRect();
      if (item.top < box.top || item.bottom > box.bottom)
        links.scrollTop += item.top - box.top - (box.height - item.height)/2;
    }
    function trackSection(){
      // 取顶栏下方的阅读位置，连续的章、节标题也能分别定位。
      const line = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) + 12;
      let current = sections[0].link;
      for (const {link,target} of sections) {
        if (target.getBoundingClientRect().top > line) break;
        current = link;
      }
      if (scrollY + innerHeight >= document.documentElement.scrollHeight - 1)
        current = sections.at(-1).link;
      if (current === active) return;
      active?.removeAttribute('aria-current');
      active = current;
      active.setAttribute('aria-current','location');
      revealActive();
    }
    function setOutline(open){
      toggle.setAttribute('aria-expanded',String(open));
      if (open) revealActive();
    }
    toggle.onclick = ()=>setOutline(toggle.getAttribute('aria-expanded') !== 'true');
    outline.addEventListener('click',e=>{
      const link = e.target.closest('a');
      if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      if (link.hash === '#notes') notes.open = true;
      setOutline(false);
    });
    outline.addEventListener('keydown',e=>{
      if (e.key==='Escape' && toggle.getAttribute('aria-expanded')==='true'){
        setOutline(false);
        toggle.focus({preventScroll:true});
      }
    });
    function dismissOutline(e){
      if (!outline.contains(e.target)) setOutline(false);
    }
    document.addEventListener('pointerdown',dismissOutline);
    document.addEventListener('focusin',dismissOutline);
    new ResizeObserver(revealActive).observe(links);
    const state = {size:innerWidth<680?18:20,face:'serif',space:'2.05'};
    try {
      const saved = JSON.parse(localStorage.getItem('zxl.typesetting'));
      if (saved && Number.isInteger(saved.size) && saved.size>=16 && saved.size<=24
          && ['sans','serif'].includes(saved.face) && ['1.75','2.05'].includes(saved.space)) {
        Object.assign(state,saved);
      }
    } catch {}
    function paint(){
      article.style.fontSize = state.size+'px';
      article.style.setProperty('--leading',state.space);
      article.classList.toggle('serif',state.face==='serif');
      $('#size').textContent = state.size;
      $('#smaller').disabled = state.size<=16;
      $('#larger').disabled = state.size>=24;
      panel.querySelectorAll('[data-face],[data-space]').forEach(b=>{
        const k = b.dataset.face ? 'face':'space';
        b.setAttribute('aria-pressed', state[k]===b.dataset[k]);
      });
      progress();
    }
    function progress(){
      trackSection();
      const f = (innerHeight-article.getBoundingClientRect().top)/article.offsetHeight;
      const pct = Math.min(100,Math.max(0, Math.floor(f*100)))+'%';
      $('#percent').textContent = pct;
      document.documentElement.style.setProperty('--progress',pct);
    }
    paint();
    addEventListener('scroll',progress,{passive:true});
    document.querySelector('.preface')?.addEventListener('toggle',progress);
    addEventListener('resize',progress);
    panel.addEventListener('click',e=>{
      const b = e.target.closest('button');
      if (!b) return;
      const anchor = paras.find(p=>p.getBoundingClientRect().bottom>100);
      const y = anchor?.getBoundingClientRect().top;
      if (b.id==='smaller') state.size--;
      else if (b.id==='larger') state.size++;
      else Object.assign(state,b.dataset);
      paint();
      if(anchor) window.scrollBy({top:anchor.getBoundingClientRect().top-y,behavior:'instant'});
      try { localStorage.setItem('zxl.typesetting',JSON.stringify(state)); } catch {}
    });
    const library = $('#library'), position = $('#position'), thought = $('#thought');
    const notes = $('.notes-toggle');
    function revealNote(){
      if (location.hash === '#notes' && notes) notes.open = true;
      if (!/^#n[0-9]+$/.test(location.hash)) return;
      const note = document.getElementById(location.hash.slice(1));
      if (notes && note) {
        notes.open = true;
        note.scrollIntoView({block:note.offsetHeight>innerHeight-220?'start':'center',behavior:'instant'});
      }
    }
    addEventListener('hashchange',revealNote);
    addEventListener('load',revealNote);
    $('#annotations').onclick = ()=>{
      notes.open = true;
      notes.scrollIntoView({block:'start'});
      notes.querySelector('summary').focus({preventScroll:true});
    };
    function toggleFocus(){
      const top=article.getBoundingClientRect().top;
      const on=document.body.classList.toggle('focused');
      if (top<100) window.scrollBy({top:article.getBoundingClientRect().top-top,behavior:'instant'});
      $('#focus').setAttribute('aria-pressed',on);
      $('#focus em').textContent=on?'退出':'专注';
    }
    $('#focus').onclick = toggleFocus;
    document.addEventListener('keydown',e=>{
      if (e.key==='Escape' && !dialog.open && document.body.classList.contains('focused')) toggleFocus();
    });

    // 全卷共用书签与摘记。每段可保存一条摘记，再次打开可以修改。
    const work=location.pathname.split('/').pop();
    const title=$('.read-head h1').textContent;
    function preview(p){
      const copy=p.cloneNode(true);
      copy.querySelector('.pno').remove();
      return copy.textContent.slice(0,48);
    }
    function openLibrary(memo){
      list.hidden=panel.hidden=true;
      library.hidden=false;
      const kind=memo?'摘记':'书签', key=memo?'zxl.memos':'zxl.bookmarks';
      $('#panel-name').textContent='全卷'+kind;
      const feedback=$('#feedback');
      feedback.textContent='仅保存在本机浏览器中';
      let records=[];
      try {
        records=JSON.parse(localStorage.getItem(key)||'[]').filter(r=>
          /^v1-0(0[1-9]|1[0-8])\.html$/.test(r.work) && /^p[1-9]\d*$/.test(r.id));
      } catch { feedback.textContent='无法读取本机记录'; }
      const selected=getSelection()?.anchorNode?.parentElement?.closest('.para');
      const current=selected || paras.find(p=>p.getBoundingClientRect().bottom>Math.min(190,innerHeight*.32)) || paras.at(-1);
      if(!position.length) paras.forEach((p,i)=>position.add(new Option('第 '+(i+1)+' 段　'+preview(p),p.id)));
      position.value=current.id;
      thought.hidden=!memo;
      const matches=r=>r.work===work && r.id===position.value;
      function refresh(){
        const existing=records.find(matches);
        thought.value=existing?.text||'';
        $('#save-record').textContent=existing&&memo?'更新摘记':'保存'+kind;
        $('#save-record').disabled=!!existing&&!memo;
        const container=$('#records');
        container.replaceChildren();
        for(const r of records){
          const row=document.createElement('div'), link=document.createElement('a'), del=document.createElement('button');
          link.href=r.work+'#'+r.id;
          link.textContent=r.title+' · 第 '+r.id.slice(1)+' 段';
          link.onclick=()=>dialog.close();
          del.textContent='删除';
          del.onclick=()=>{
            if (memo&&!confirm('删除这条摘记？')) return;
            save(records.filter(item=>item!==r),'已删除');
          };
          const body=document.createElement('p');
          body.textContent=r.text || r.preview;
          row.append(link,del,body);
          container.append(row);
        }
      }
      function save(next,message){
        try {localStorage.setItem(key,JSON.stringify(next));}
        catch {feedback.textContent='保存失败，请检查浏览器存储权限或空间';return;}
        records=next;
        feedback.textContent=message;
        refresh();
      }
      position.onchange=refresh;
      $('#save-record').onclick=()=>{
        const id=position.value, text=memo?thought.value.trim():'';
        if (memo&&!text){feedback.textContent='请先填写摘记';thought.focus();return;}
        const record={work,id,title,text,preview:preview(document.getElementById(id))};
        save([record,...records.filter(r=>!matches(r))],kind+'已保存');
      };
      refresh();
      dialog.showModal();
      dialog.scrollTop=0;
    }
    $('#bookmark').onclick=()=>openLibrary(false);
    $('#memo').onclick=()=>openLibrary(true);
    function show(index){
      library.hidden=true;
      list.hidden = !index;
      panel.hidden = index;
      $('#panel-name').textContent = index ? '段落导航' : '阅读排版';
      if (index && !list.children.length) {
        paras.forEach((p,i)=>{
          const a = document.createElement('a');
          a.href = '#'+p.id;
          const num = document.createElement('span');
          num.textContent = String(i+1).padStart(2,'0');
          a.append(num,preview(p));
          a.onclick = ()=>dialog.close();
          list.append(a);
        });
      }
      dialog.showModal();
      if (index) {
        const i = paras.findIndex(p=>p.getBoundingClientRect().bottom>100);
        const item = list.children[i] || list.lastElementChild;
        list.querySelector('[aria-current]')?.removeAttribute('aria-current');
        item.setAttribute('aria-current','location');
        item.focus();
      }
    }
    $('#jump').onclick = ()=>show(true);
    $('#settings').onclick = ()=>show(false);
    dialog.onclick = e=>{if(e.target===dialog)dialog.close();};
  }

})();
"""
os.makedirs(os.path.join(SITE, "assets"), exist_ok=True)
with open(os.path.join(SITE, "assets", "app.js"), "w", encoding="utf-8") as f:
    f.write(APP_JS)

# ---------- 生成 ----------
build_index()
build_pyramid()
build_works()
for w in WORKS:
    build_work(w)
build_concepts_index()
for c in CONCEPTS:
    build_concept(c)
build_tool()
build_redirects()
build_quotes()
build_search()

n = 0
for root, _, files in os.walk(SITE):
    for fn in files:
        n += 1
print("生成完毕：%d 个文件 -> %s" % (n, SITE))
