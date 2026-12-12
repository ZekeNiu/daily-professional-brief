"""Build a reusable mail body from the published two-column edition."""
from pathlib import Path
from editor_efficiency import read, write, render_email

def sync(root):
    journal=read(root/'data/latest.json',{})
    social=read(root/'data/social/latest.json',{})
    date=journal.get('latest')
    if not date or social.get('latest')!=date:
        print('No matching latest editions; skip mail render')
        return
    analysis=read(root/'data/topic-analysis'/(date+'.json'))
    out=root/'data/social/editor'
    for links,name in [(True,'email-latest.html'),(False,'email-latest-no-site.html')]:
        content=render_email(root,date,links,analysis)
        path=out/name
        path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists() or path.read_text(encoding='utf-8')!=content:
            path.write_text(content,encoding='utf-8')
    write(out/'email-latest.json',dict(date=date,body='data/social/editor/email-latest.html',body_no_site='data/social/editor/email-latest-no-site.html'))
    print('Prepared both reusable mail bodies for '+date)
if __name__=='__main__':
    sync(Path(__file__).resolve().parents[1])
