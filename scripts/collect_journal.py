"""Collect compact research metadata from Europe PMC; no model API or credentials."""
from __future__ import annotations
import argparse, datetime as dt, json, urllib.parse, urllib.request
from pathlib import Path
from editor_efficiency import identities, canonical, read, write, TZ

API='https://www.ebi.ac.uk/europepmc/webservices/rest/search'
QUERIES={
 'sport':[
 ('training','"strength training" OR "resistance training" OR "athletic performance" OR "training load" OR "sports performance"'),
 ('physiology','"exercise physiology" OR "muscle fatigue" OR "exercise metabolism" OR "exercise adaptation" OR "neuromuscular"'),
 ('biomechanics','"sports biomechanics" OR "gait biomechanics" OR "motion capture" OR "muscle tendon" OR "motor control"'),
 ('monitoring','"wearable sensors" OR "exercise testing" OR "sports nutrition" OR "heat acclimation" OR "altitude training"')],
 'health':[
 ('injury','"sports injury" OR "injury prevention" OR "anterior cruciate ligament" OR "return to sport"'),
 ('rehab','"exercise rehabilitation" OR "musculoskeletal rehabilitation" OR "therapeutic exercise" OR "sports rehabilitation"'),
 ('health','"exercise medicine" OR "exercise intervention" OR "cardiac rehabilitation" OR "exercise sleep"')]
}

def query(terms,start,end):
    q=f'({terms}) AND FIRST_PDATE:[{start} TO {end}]'
    url=API+'?'+urllib.parse.urlencode(dict(query=q,format='json',resultType='lite',pageSize=35,sort='P_PDATE_D desc'))
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'daily-professional-brief/2.0'}),timeout=18) as r:
        return json.load(r)

def collect(root,output):
    now=dt.datetime.now(TZ)
    start=(now.date()-dt.timedelta(days=3)).isoformat();end=now.date().isoformat()
    hist=read(root/'data/social/editor/history.json',{}) or {}
    known_url={r[4] for r in hist.get('records',[])}
    known_id={i for r in hist.get('records',[]) for i in r[5]}
    result=dict(version=1,as_of=now.isoformat(),start=start,end=end,groups={},status=[])
    for domain,groups in QUERIES.items():
        merged={}
        for label,terms in groups:
            try:
                data=query(terms,start,end)
                hits=data['resultList']['result']
                result['status'].append(dict(domain=domain,group=label,hit_count=data.get('hitCount'),returned=len(hits),status='ok'))
                for x in hits:
                    pmid=x.get('pmid');doi=x.get('doi')
                    url=('https://doi.org/'+doi if doi else 'https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/' if pmid else 'https://europepmc.org/article/'+str(x.get('source'))+'/'+str(x.get('id')))
                    ids=identities(url,('PMID:'+pmid if pmid else ''))
                    key=ids[0] if ids else canonical(url)
                    if key in merged:
                        if label not in merged[key]['groups']: merged[key]['groups'].append(label)
                        continue
                    merged[key]=dict(title=x.get('title'),url=url,identifiers=ids,journal=x.get('journalTitle'),
                        first_publication=x.get('firstPublicationDate'),publication_type=x.get('pubType'),
                        groups=[label],previously_reported=bool(known_id.intersection(ids) or canonical(url) in known_url))
            except Exception as exc:
                result['status'].append(dict(domain=domain,group=label,status='error',error=str(exc)[:180]))
        result['groups'][domain]=list(merged.values())
    write(output,result)
    print(json.dumps({'status':result['status'],'counts':{k:len(v) for k,v in result['groups'].items()}},ensure_ascii=False))
    return result

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);args=a.parse_args()
    collect(Path(__file__).resolve().parents[1],args.output)
