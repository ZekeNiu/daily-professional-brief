"""Incremental AI topic review with full, unchanged publication validation."""
from __future__ import annotations
import argparse
import datetime as dt
import json
from pathlib import Path
from sync_briefs import sync
from topic_analysis import fingerprint, apply_analysis
from editor_efficiency import read, write, render_email, FIELDS

CHANNELS = [('journal','data/trends'),('social','data/social/trends')]


def compact_record(x):
    return {k:x[k] for k in FIELDS if k in x}


def index_record(x):
    return [x['id'], x['domain'], x.get('short_title') or x['title']]


def build_channel(current, old, previous, full):
    records = {x['id']:compact_record(x) for x in current['items']}
    before = {x['id']:compact_record(x) for x in old.get('items',[])}
    valid_previous = bool(previous and old and previous.get('source_fingerprint') == fingerprint(old['items']))
    full = full or not valid_previous
    changed = set(records) if full else {i for i,x in records.items() if before.get(i) != x}
    baseline = []
    if not full:
        for topic in previous.get('topics',[]):
            surviving = [i for i in topic['item_ids'] if i in records and i not in changed]
            if set(topic['summary_refs']) <= set(surviving) and len({records[i]['url'].rstrip('/') for i in topic['summary_refs']}) >= 2:
                baseline.append(topic | {'item_ids':surviving})
            else:
                changed.update(i for i in topic['item_ids'] if i in records)
    assigned = {i for t in baseline for i in t['item_ids']}
    historical = [index_record(x) for i,x in records.items() if i not in changed and i not in assigned]
    return dict(start=current['start'],end=current['end'],source_fingerprint=fingerprint(list(records.values())),
                mode='full' if full else 'incremental', total_records=len(records),
                records=[x for i,x in records.items() if i in changed],
                previous_topics=previous.get('topics',[]) if full else baseline,
                historical_unassigned=historical,
                historical_columns=['id','domain','title'])


def materialize(root, date, prepared, decisions):
    """AI returns only new/revised topics, explicit deletions. Script fills all unchanged/unassigned IDs."""
    if decisions.get('date') != date or decisions.get('version') != 1:
        raise ValueError('Wrong decision edition/version')
    generated = decisions['generated_at']
    if dt.datetime.fromisoformat(generated.replace('Z','+00:00')).tzinfo is None:
        raise ValueError('Timezone required')
    analysis = dict(version=1,date=date,generated_at=generated,generated_by='ChatGPT',channels={},
                    review={'last_full_date':prepared['last_full_date']})
    for channel, folder in CHANNELS:
        part=prepared['channels'][channel]
        decision=decisions['channels'][channel]
        if decision.get('source_fingerprint') != part['source_fingerprint']:
            raise ValueError('Stale decision input: '+channel)
        current=read(root/folder/(date+'.json'))
        ids={x['id'] for x in current['items']}
        retained={} if part['mode']=='full' else {t['id']:t for t in part['previous_topics']}
        drop=decision.get('remove_topic_ids',[])
        if len(set(drop)) != len(drop) or not set(drop) <= set(retained):
            raise ValueError('Unknown/duplicate removed topic: '+channel)
        for t in drop:
            retained.pop(t)
        replacements=decision['topics']
        if len({t['id'] for t in replacements}) != len(replacements):
            raise ValueError('Duplicate replacement topic: '+channel)
        if set(drop) & {t['id'] for t in replacements}:
            raise ValueError('Topic cannot be both removed and replaced')
        for t in replacements:
            retained[t['id']]=t
        topics=list(retained.values())
        assigned=[i for t in topics for i in t['item_ids']]
        if len(assigned)!=len(set(assigned)) or not set(assigned)<=ids:
            raise ValueError('Duplicate or unknown record assignment: '+channel)
        analysis['channels'][channel]=dict(start=part['start'],end=part['end'],
             source_fingerprint=part['source_fingerprint'],topics=topics,unassigned_ids=sorted(ids-set(assigned)))
    # Validate with the existing production validator, without overwriting published analysis.
    target=root/'data/topic-analysis'/(date+'.json')
    old=target.read_bytes() if target.exists() else None
    try:
        write(target,analysis)
        for channel,folder in CHANNELS:
            apply_analysis(root,read(root/folder/(date+'.json')))
    finally:
        if old is None:
            target.unlink(missing_ok=True)
        else:
            target.write_bytes(old)
    return analysis


def prepare(root,date):
    out=root/'data/topic-input'
    earlier=[p for p in sorted((root/'data/topic-analysis').glob('????-??-??.json')) if p.stem<date]
    previous=read(earlier[-1],{}) if earlier else {}
    previous_date=previous.get('date')
    # Read immutable previous published snapshots BEFORE sync rebuilds draft files.
    old={channel:read(root/folder/(previous_date+'.json'),{}) if previous_date else {} for channel,folder in CHANNELS}
    last_full=previous.get('review',{}).get('last_full_date')
    full=not last_full or (dt.date.fromisoformat(date)-dt.date.fromisoformat(last_full)).days>=7
    sync(root,apply_topics=False)
    result=dict(version=2,date=date,channels={})
    full_data=dict(version=1,date=date,channels={})
    for channel,folder in CHANNELS:
        current=read(root/folder/(date+'.json'))
        prev=previous.get('channels',{}).get(channel,{})
        part=build_channel(current,old[channel],prev,full)
        result['channels'][channel]=part
        full_data['channels'][channel]=dict(start=part['start'],end=part['end'],source_fingerprint=part['source_fingerprint'],
            records=[compact_record(x) for x in current['items']],previous_topics=prev.get('topics',[]))
    result['last_full_date']=date if all(p['mode']=='full' for p in result['channels'].values()) else last_full
    write(out/(date+'-full.json'),full_data)
    # Full records for targeted follow-up are separated by channel/domain; no need to fetch them all.
    for channel,part in full_data['channels'].items():
        for domain,name in [('运动科学','sport'),('运动健康','health'),('AI','ai'),('全球重要事件','global')]:
            write(out/(date+'-'+channel+'-'+name+'.json'),[x for x in part['records'] if x['domain']==domain])
    decisions=read(out/(date+'-decisions.json'))
    analysis=read(root/'data/topic-analysis'/(date+'.json'))
    if decisions:
        analysis=materialize(root,date,result,decisions)
        write(out/(date+'-analysis.json'),analysis)
    for site_links,suffix in [(True,'-email.html'),(False,'-email-no-site.html')]:
        path=out/(date+suffix)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(render_email(root,date,site_links,analysis),encoding='utf-8')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date',required=True)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    result=prepare(Path(__file__).resolve().parents[1],args.date)
    write(args.output,result)
    print('Topic input: '+str(args.output)+'; '+', '.join(f'{k}: {v["mode"]}, {len(v["records"])}/{v["total_records"]} full records' for k,v in result['channels'].items()))
