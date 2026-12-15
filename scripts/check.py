"""Verify the public tree, including every chapter anchor, without a network connection."""
from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
import re,json
from catalogue import ROOT, records

class Inspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.urls=[]
        self.h1=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids, (tag,attrs)
            self.ids.add(attrs['id'])
        if tag=='h1': self.h1+=1
        for key in ('href','src'):
            if key in attrs:self.urls.append(attrs[key])

site=ROOT/'docs'
def check():
    pages={}
    docs=records()
    for path in site.rglob('*'):
        if not path.is_file():continue
        assert path.suffix in ('.html','.css','.js','.woff2','.txt') or path.name=='.nojekyll', path
        if path.suffix!='.html':continue
        s=path.read_text()
        assert 'старого вильнюса' not in s.lower(),path
        p=Inspector()
        p.feed(s)
        p.close()
        assert p.h1==1,path
        pages[path.name]=p
    assert len(pages)==len(docs)+12
    for key in docs:assert key+'.html' in pages
    for key,headings in json.loads((ROOT/'research/anchors.json').read_text()).items():
        for heading,(section,*entries) in headings.items():
            expected={section,*('entry-'+str(i) for i in entries)}
            missing=expected-pages[key+'.html'].ids
            assert not missing,(key,heading,missing)
    for page,p in pages.items():
        for url in p.urls:
            target,_,frag=url.partition('#')
            target=target.partition('?')[0]
            target=target or page
            assert not (':' in target or '..' in target),(page,url)
            assert target in pages or (target.startswith('assets/') and (site/target).is_file()),(page,url)
            if frag:assert frag in pages[target].ids,(page,url)
    for url in re.findall(r'url\(([^)]+)\)',(site/'assets/wiki.css').read_text()):
        assert (site/'assets'/url).is_file(),url
    print(f'{len(pages)} pages, {sum(len(p.urls) for p in pages.values())} internal URLs checked')
    print(Counter(r['kind'] for r in docs.values()))
if __name__=='__main__':check()
