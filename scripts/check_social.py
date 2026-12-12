"""Check the social column's publication, dates and displayed chart counts."""
import datetime as dt
import json
from pathlib import Path
from build_social import validate
from topic_analysis import ACTIVE_FROM, fingerprint

root = Path(__file__).resolve().parents[1]
out = root / 'data/social'
sources = json.loads((out / 'sources.json').read_text())
assert sources['total'] == len(sources['sources'])
assert sources['feeds_connected'] == sum(x['status'] == 'feed_ok' for x in sources['sources'])
assert len({s['id'] for s in sources['sources']}) == sources['total']
for p in sorted(out.glob('????-??-??.json')):
    d = json.loads(p.read_text()); validate(d)
    trend = json.loads((root / d['trends_url']).read_text())
    dates = [(dt.date.fromisoformat(d['date']) - dt.timedelta(days=13-i)).isoformat() for i in range(14)]
    assert trend['start'] == dates[0] and trend['end'] == dates[-1]
    assert len({i['id'] for i in trend['items']}) == len(trend['items'])
    assert all(dates[0] <= x['date'] <= dates[-1] for x in trend['items'])
    assert sum(r['item_count'] for r in trend['rows']) == trend['total_items'] == len(trend['items'])
    for row in trend['rows']:
        assert [p['date'] for p in row['points']] == dates
        for point in row['points']:
            actual = [x for x in trend['items'] if x['date'] == point['date'] and x['topic_id'] == row['id']]
            assert set(point['item_ids']) == {x['id'] for x in actual}
            assert point['value'] == len({source for x in actual for source in x['sources']})
    assert f'data/social/{d["date"]}.json' == f'data/social/{p.name}'
print(f'PASS: social publication and source/day chart counts; {sources["total"]} sources, {sources["feeds_connected"]} connected feeds')

# Both columns expose dated directions whose links resolve inside that snapshot.
for folder, window in [('data', 30), ('data/social', 14)]:
    for p in sorted((root / folder).glob('????-??-??.json')):
        edition = json.loads(p.read_text())
        trend = json.loads((root / edition['trends_url']).read_text())
        end = dt.date.fromisoformat(edition['date'])
        assert trend['start'] == (end - dt.timedelta(days=window-1)).isoformat()
        assert trend['end'] == edition['date']
        ids = {x['id'] for x in trend['items']}
        assert len(ids) == len(trend['items']) == trend['total_items']
        assert sum(x['item_count'] for x in trend['rows']) == len(ids)
        for row in trend['rows']:
            for point in row['points']:
                actual = [x for x in trend['items'] if x['topic_id'] == row['id'] and x['date'] == point['date']]
                assert set(point['item_ids']) == {x['id'] for x in actual}
                expected = len(actual) if folder == 'data' else len({s for x in actual for s in x['sources']})
                assert point['value'] == expected
        for direction in trend['directions']:
            dates = [x['date'] for x in direction['evidence']]
            assert dates == sorted(dates)
            assert all(x['id'] in ids and trend['start'] <= x['date'] <= trend['end'] for x in direction['evidence'])
            assert all(x['url'].startswith('https://') for x in direction['evidence'])
            assert direction['source_count'] == len({s for x in direction['evidence'] for s in x['sources']})
        if edition.get('trend_directions'):
            assert {x['id'] for x in edition['trend_directions']} == {x['id'] for x in trend['directions']}
print('PASS: journal 30-day and social 14-day snapshots, editorial references, deduplication and chart units')

# New editions must publish their own AI grouping, never yesterday's labels or
# an unnoticed return to keyword categories. Older archives retain their basis.
for folder in ['data', 'data/social']:
    pointer = json.loads((root / folder / 'latest.json').read_text())
    edition = json.loads((root / pointer['url']).read_text())
    if edition['date'] < ACTIVE_FROM:
        continue
    trend = json.loads((root / edition['trends_url']).read_text())
    assert trend.get('topic_mode') == 'ai', f"Missing dated AI topic analysis: {folder} {edition['date']}"
    assert trend['topic_analysis']['source_fingerprint'] == fingerprint(trend['items'])
    for row in trend['rows']:
        if row['kind'] != 'topic':
            continue
        members = {x['id'] for x in trend['items'] if x['topic_id'] == row['id']}
        assert set(row['summary_refs']) <= members
        assert len(row['summary_refs']) >= 2
        assert row['summary'] and row['confidence_reason']
print('PASS: current AI topic provenance, input freshness and source-linked summaries')

# New publications must use the bounded incremental workflow, without retroactive
# changes to historical files. Independently check the reported review dimensions.
for folder, channel in [('data','journal'),('data/social','social')]:
    pointer=json.loads((root/folder/'latest.json').read_text())
    date=pointer['latest']
    if date < '2026-12-13':
        continue
    analysis=json.loads((root/'data/topic-analysis'/f'{date}.json').read_text())
    review=analysis.get('review',{})
    assert review.get('method')=='persistent-delta-v3', 'Missing persistent delta review; run prepare workflow'
    stat=review.get('channels',{}).get(channel,{})
    part=analysis['channels'][channel]
    n=sum(len(t['item_ids']) for t in part['topics'])+len(part['unassigned_ids'])
    assert stat.get('input_records')==n and isinstance(stat.get('delta_records'),int) and 0<=stat['delta_records']<=n
    assert stat.get('mode') in ('incremental','recovery')
    if stat['mode']=='incremental':
        assert 0<=stat['new']<=6 and 0<=stat['revised']<=18 and stat['new']<=stat['revised']
print('PASS: incremental review provenance for new editions')
