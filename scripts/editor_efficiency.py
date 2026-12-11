"""Deterministic editor inputs and HTML mail; no model or network calls."""
from __future__ import annotations
import datetime as dt
import html
import json
import re
from urllib.parse import urlsplit
from build_social import canonical

TZ = dt.timezone(dt.timedelta(hours=8))
DOMAINS = ('运动科学', '运动健康', 'AI', '全球重要事件')
FIELDS = ('id', 'date', 'domain', 'url', 'title', 'short_title', 'one_liner', 'sources')
DOI = re.compile(r'10\.\d{4,9}/[^\s<>"）)]+', re.I)
PMID = re.compile(r'(?:pubmed\.ncbi\.nlm\.nih\.gov/|PMID[:：\s]+)(\d+)', re.I)
ARXIV = re.compile(r'(?:arxiv\.org/(?:abs|pdf)/|arXiv[:：\s]+)(\d{4}\.\d{4,5})(?:v\d+)?', re.I)


def read(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n'
    if not path.exists() or path.read_text(encoding='utf-8') != content:
        path.write_text(content, encoding='utf-8')


def identities(url, extra=''):
    text = url + ' ' + extra
    dois = [m.rstrip('.,;。').removesuffix('/full').removesuffix('/abstract').lower() for m in DOI.findall(text)]
    return sorted(set(['doi:' + m for m in dois] + ['pmid:' + m for m in PMID.findall(text)] +
                      ['arxiv:' + m for m in ARXIV.findall(text)]))


def build_editor_inputs(root):
    """Small rolling index, compact candidates split by domain; retain full source files."""
    out = root / 'data/social/editor'
    dates = sorted(p.stem for p in (root / 'data').glob('????-??-??.json'))
    if not dates:
        return
    collection = read(root / 'data/social/collection.json', {}) or {}
    anchor = dt.date.fromisoformat(dates[-1])
    try:
        observed = dt.datetime.fromisoformat(collection.get('as_of', '').replace('Z', '+00:00')).astimezone(TZ).date()
        anchor = max(anchor, observed)
    except (TypeError, ValueError):
        pass
    start = (anchor - dt.timedelta(days=29)).isoformat()
    records = []
    for channel, folder in [('journal', root / 'data'), ('social', root / 'data/social')]:
        for path in sorted(folder.glob('????-??-??.json')):
            if not start <= path.stem <= anchor.isoformat():
                continue
            for item in read(path, {}).get('items', []):
                source = item.get('source', {})
                url = source.get('url', '')
                if not url:
                    continue
                records.append([channel, path.stem, item['domain'], item['title'], canonical(url),
                                identities(url, ' '.join(str(item.get(k, '')) for k in ('title', 'evidence')))])
    write(out / 'history.json', dict(version=1, start=start, end=anchor.isoformat(),
        columns=['channel','edition_date','domain','title','canonical_url','identifiers'], records=records))
    by_url, by_ident = {}, {}
    for row in records:
        by_url.setdefault(row[4], set()).add(row[1])
        for ident in row[5]:
            by_ident.setdefault(ident, set()).add(row[1])
    fields = ['id','title','url','published_at','date_kind','date_verified','source_author','observed_authors','platform','language','dois','previous_briefs']
    all_candidates = collection.get('candidates', [])
    checks = read(root / 'data/social/publication-checks.json', {}) or {}
    for domain, name in [('运动科学','sport'),('运动健康','health'),('AI','ai')]:
        new, prior, excluded = [], [], []
        for item in all_candidates:
            if item.get('domain') != domain:
                continue
            url = item.get('url', '')
            checked = checks.get(url) or checks.get(canonical(url)) or {}
            row = {k: item[k] for k in fields if k in item}
            dates_seen = set(item.get('previous_briefs', [])) | by_url.get(canonical(url), set())
            ids = identities(url, ' '.join(item.get('dois', [])))
            for ident in ids:
                dates_seen |= by_ident.get(ident, set())
            if dates_seen:
                row['previous_briefs'] = sorted(dates_seen)
            if checked:
                row['publication_check'] = checked
            if checked.get('exclude'):
                excluded.append({'id': row.get('id'), 'title': row.get('title'), 'url': url, 'basis': checked.get('basis')})
            elif dates_seen:
                prior.append(row)
            else:
                new.append(row)
        write(out / (name + '.json'), dict(version=1, as_of=collection.get('as_of'), domain=domain,
             new_candidates=new, previously_reported=prior, excluded=excluded))
    write(out / 'status.json', dict(version=1, as_of=collection.get('as_of'), summary=collection.get('summary', {}),
        authors=[{k:a[k] for k in ('id','name','domain','status','feed_url','recent_item_ids') if k in a}
                 for a in collection.get('authors', [])], history_start=start, history_end=anchor.isoformat(),
        candidate_count=len(all_candidates), history_count=len(records)))


def esc(v):
    return html.escape(str(v if v is not None else ''), quote=True)


def link(url, label):
    if not isinstance(url, str) or urlsplit(url).scheme not in ('http', 'https'):
        return esc(label)
    return '<a style="color:#17624a" href="' + esc(url) + '">' + esc(label) + '</a>'


def render_email(root, date, site_links=True, analysis=None):
    """Render the exact two dated JSONs; no second editorial generation."""
    base = 'https://zekeniu.github.io/daily-professional-brief/'
    page = base + 'briefs/' + date + '/'
    parts = ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"></head><body style="margin:0;background:#f3f5f4;font-family:Arial,Microsoft YaHei,sans-serif;color:#20312a"><div style="max-width:780px;margin:auto;background:white;padding:28px;line-height:1.65">',
             '<h1 style="color:#164d3a;margin:0">每日专业资讯简报｜' + esc(date) + '</h1>']
    if site_links:
        for url, label in [(page,'查看今日网页版'),(page+'?channel=social','社媒热点与近期趋势')]:
            parts.append('<a style="display:inline-block;background:#23664e;color:white;padding:10px 16px;margin:12px 8px 12px 0;border-radius:6px;text-decoration:none" href="' + esc(url) + '">' + esc(label) + '</a>')
    for channel, folder, heading in [('journal','data','科学期刊'),('social','data/social','社媒热点')]:
        edition = read(root / folder / (date + '.json'))
        if edition is None:
            raise ValueError('Missing edition for email: ' + folder)
        summary = edition['summary']
        counts = ' · '.join(('运动表现' if d == '运动科学' else d) + ' ' + str(n) for d,n in summary['counts'].items() if n)
        parts.extend(['<h2 style="color:#164d3a;border-bottom:1px solid #dce6df;padding-bottom:6px">'+heading+'</h2>',
                      '<p><strong>本期摘要｜'+esc(summary['total'])+' 条 · '+esc(counts)+'</strong><br>'+esc(summary.get('signal',''))+'</p>',
                      '<table style="width:100%;border-collapse:collapse;font-size:13px" cellpadding="7"><thead><tr style="background:#e9f0ec;text-align:left">'])
        for label in ('优先级','领域','主题','一句话结论','实践意义','证据类型'):
            parts.append('<th>'+label+'</th>')
        parts.append('</tr></thead><tbody>')
        for item in edition['items']:
            values = (item.get('priority'), '运动表现' if item['domain']=='运动科学' else item['domain'], item.get('short_title') or item['title'],
                      item.get('one_liner'), item.get('practice'), item.get('evidence'))
            parts.append('<tr style="border-bottom:1px solid #e1e7e3">'+''.join('<td style="vertical-align:top">'+esc(v)+'</td>' for v in values)+'</tr>')
        parts.append('</tbody></table>')
        if channel == 'social' and analysis:
            topics = analysis.get('channels', {}).get(channel, {}).get('topics', [])
            if topics:
                parts.append('<h3 style="color:#23664e">近期讨论脉络</h3>')
                for t in topics:
                    parts.append('<p><b>'+esc(t['label'])+'：</b>'+esc(t['summary'])+'（'+esc(t['confidence'])+'）</p>')
        for domain in DOMAINS:
            items = [i for i in edition['items'] if i['domain'] == domain]
            if not items:
                continue
            parts.append('<h3 style="color:#23664e">'+esc('运动表现' if domain=='运动科学' else domain)+'</h3>')
            note = edition.get('section_notes', {}).get(domain)
            if note:
                parts.append('<p>'+esc(note)+'</p>')
            for i in items:
                parts.append('<div style="border:1px solid #e1e7e3;border-radius:6px;padding:14px;margin:12px 0"><strong>'+esc(i.get('short_title') or i['title'])+'</strong>')
                if i.get('short_title') and i['short_title'] != i['title']:
                    parts.append('<div style="font-size:12px;color:#68766d">'+esc(i['title'])+'</div>')
                if channel=='social':
                    parts.append('<div style="font-size:12px;color:#68766d">'+esc(' · '.join(str(i.get(k) or '') for k in ('author','platform','published_date')) )+'</div>')
                for key,label in [('what','发生了什么'),('why','为什么值得关注'),('practice','对实践的意义'),('evidence','证据与来源'),('limit','补充信息')]:
                    if i.get(key):
                        parts.append('<p style="margin:7px 0"><b>'+label+'：</b>'+esc(i[key])+'</p>')
                parts.append('<p style="font-size:13px">置信度：'+esc(i.get('confidence'))+' '+esc(i.get('confidence_reason'))+'</p>')
                source=i.get('source',{})
                parts.append('<p style="font-size:13px">'+link(source.get('url'), source.get('label') or source.get('title') or '原始来源'))
                for r in i.get('references',[]):
                    parts.append(' · '+link(r.get('url'), r.get('label') or '参考来源'))
                parts.append('</p></div>')
        judgment=edition.get('professional_judgment',[])
        if isinstance(judgment,str):
            judgment=[judgment]
        if judgment:
            parts.append('<h3>本期专业判断</h3>')
            for p in judgment:
                parts.append('<p>'+esc(p)+'</p>')
    if site_links:
        parts.append('<p>'+link(base+'archive.html','历史简报')+' · '+link(base+'archive.html?channel=social','社媒历史')+'</p>')
    return ''.join(parts)+'</div></body></html>\n'
