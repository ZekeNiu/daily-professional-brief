import datetime as dt
from prepare_topic_input import build_channel
from topic_analysis import fingerprint
from editor_efficiency import candidate_version, reviewed_state

def r(i,title=None,sources=None):
    return dict(id=i,date='2026-12-12',domain='AI',url='https://example.com/'+i,title=title or i,sources=sources or ['a'])
old=dict(items=[r('a'),r('b'),r('c')],start='2026-11-13',end='2026-12-12')
prev=dict(source_fingerprint=fingerprint(old['items']),topics=[dict(id='test-topic',domain='AI',label='测试议题',item_ids=['a','b'],summary_refs=['a','b'])])
current=dict(items=[r('a',sources=['a','b']),r('b'),r('c'),r('d')],start='2026-11-14',end='2026-12-13')
part,base,delta,hist=build_channel(current,old,prev)
assert part['mode']=='incremental' and [x['id'] for x in delta]==['d'] and len(base)==1 and len(hist)==1
current['items']=[r('a'),r('c'),r('d')]
part,base,delta,hist=build_channel(current,old,prev)
assert not base and [x['id'] for x in delta]==['d']
part,base,delta,hist=build_channel(current,old,dict(source_fingerprint='invalid'))
assert part['mode']=='recovery' and len(delta)==3
item=dict(url='https://example.com/x',title='A',published_at='2026-12-12',date_kind='published')
ledger={item['url']:dict(version=candidate_version(item),status='not_selected',reviewed_on='2026-12-12',revisit_on='2026-12-19')}
assert reviewed_state(item,ledger,dt.date(2026,12,13))
assert not reviewed_state(item|{'title':'B'},ledger,dt.date(2026,12,13))
assert not reviewed_state(item,ledger,dt.date(2026,12,19))
print('PASS: persistent baseline, metadata-only changes, expiry, recovery and candidate cache')
