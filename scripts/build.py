"""Generate self-contained, interlinked HTML documents from the edited catalogue."""
import json,re,collections,itertools,hashlib
from html import escape as h
from catalogue import ROOT,CATS,GROUPS,DUPLICATES,records,episodes,eligible
from linking import text_links, FORMS

OUT=ROOT/'docs'
OUT.mkdir(exist_ok=True)
D=episodes(records())
def revision(*paths):
    digest=hashlib.sha256()
    for path in paths:digest.update(path.read_bytes())
    return digest.hexdigest()[:12]

assets=OUT/'assets'
styles=revision(assets/'wiki.css')
client=revision(assets/'wiki.js')
edition=revision(ROOT/'scripts/build.py',ROOT/'scripts/catalogue.py',
                 *sorted(p for p in (ROOT/'research').rglob('*') if p.is_file()))
S={int(k):v for k,v in json.loads((ROOT/'research'/'references.json').read_text()).items()}
groups={i:(slug,name) for slug,name,ns in GROUPS for i in ns}
books={}
for line in (ROOT/'research'/'books.tsv').read_text().splitlines():
    n,title,author=line.split('\t')
    assert author=='Макс Фрай', (n,title,author)
    n=int(n)
    books[n]='b'+str(n)
    D[books[n]].update(title=title,author=author,num=n,group=groups[n][1])
assert set(S)==set(groups)==set(books) and sum(x['kind']=='B' for x in D.values())==len(books)
back=collections.defaultdict(list)
marks=collections.defaultdict(lambda: collections.defaultdict(list))
mentions=collections.defaultdict(list)
sections=collections.defaultdict(dict)
source_dest={}
published=json.loads((ROOT/'research/anchors.json').read_text())

def new_id(title,pos=0):
    return hashlib.sha256(f'{title}|{pos}'.encode()).hexdigest()[:12]

# Keep links from the first edition working when a new chapter is inserted.
def entry_id(key,title):
    pos=1+len(sections[key].get(title,[]))
    previous=published.get(key,{}).get(title,[])
    return 'entry-'+(str(previous[pos]) if pos<len(previous) else new_id(title,pos))

for key,r in D.items():
    for k in r['links']:
        assert k in D and key!=k,(key,k)
        back[k].append(key)
    for title,refs,body,q in r.get('episodes',[]):
        aid=entry_id(key,title)
        sections[key].setdefault(title,[]).append((aid,refs,body,q))
        for n,p in refs:
            source_dest.setdefault((key,n,p),aid)
    for n,p in r['ref']:
        assert eligible(n,p) and str(p) in S[n][0],(n,p,key)
        if key!=books[n]:back[books[n]].append(key)
        marks[n][p].append(key)

# Source order for books. Opening paragraphs may refer to a different volume.
for n,key in books.items():
    def first_passage(title):
        return next((p for _,refs,_,_ in sections[key][title] for book,p in refs
                     if book==n and p>0),float('inf'))
    sections[key]={t:sections[key][t] for t in sorted(sections[key],key=first_passage)}
for line in (ROOT/'research/order.tsv').read_text().splitlines():
    if not line or line.startswith('#'):continue
    key,*order=line.split('|')
    assert len(set(order))==len(order) and set(order)<=sections[key].keys(),line
    sections[key]={t:sections[key][t] for t in order} | sections[key]
for n,(labels,found) in S.items():
    for k,p in found.items():
        if k not in back[books[n]] and k not in D[books[n]]['links']:
            mentions[k].append((n,p))
            mentions[books[n]].append((k,p))
        # Keep a resolvable anchor for every automatic lookup, even if it is the only one.
        if k not in marks[n][p] and (k,p) in mentions[books[n]]:
            marks[n][p].append(k)

def unique(a):return list(dict.fromkeys(a))
def norm(t):return t.lower().replace('ё','е').strip(' «»')
def namekey(k):return norm(re.sub(r'^(?:Сэр|Леди|Мадам|Магистр|Мастер) ','',D[k]['title']))
def link(k,text=None,cls='',anchor=''):
    attr=f' class="{cls}"' if cls else ''
    return f'<a{attr} href="{k}.html{anchor}">{h(text or D[k]["title"])}</a>'
def related(k):
    return [x for x in unique(D[k]['links']+back[k]) if D[x]['kind']!='B' and x!=k]
def count(n,forms=('статья','статьи','статей')):
    a=n%10
    return str(n)+' '+forms[2 if 11<=n%100<=14 else 0 if a==1 else 1 if 2<=a<=4 else 2]
def grp(n):return f'books.html#{groups[n][0]}'
def cat(code):return CATS[code][0]+'.html'
def klist(code):return sorted([k for k in D if D[k]['kind']==code],key=namekey)
def chapter(n,p):
    t=S[n][0][str(p)]
    if p<0:return 'Примечания'
    if norm(t)==norm(D[books[n]]['title']) or norm(t) in {'хроники ехо','макс фрай','фрай максим'}:return ''
    return t
def anchor(p):
    return ('p'+str(p)) if p>0 else ('note'+str(-p))
def number(p):
    return f'§ {p}' if p>0 else f'Примечание {-p}'
def label(n,p):
    t=chapter(n,p) if p>0 else ''
    return (h(t)+' · ' if t else '')+number(p)
def quotation(q,refs):
    if not q:return ''
    n,p=refs[0]
    b=books[n]
    ref=f'<a href="{b}.html#{anchor(p)}">{h(D[b]["title"])} <span>· {label(n,p)}</span></a>'
    return '<figure><blockquote>'+h(q)+'</blockquote><figcaption>'+ref+'</figcaption></figure>'
def quote(k):
    return quotation(D[k]['quote'],D[k]['lead'])
# Index only the links that really occur in the body of an article. Headings
# come from the referring article, and each jump targets its first matching paragraph.
context=collections.defaultdict(dict)
formatted={}
def format_article(k):
    row=D[k]
    pool=related(k)
    pool+=unique(i for i in [*row['links'],*(books[n] for n,p in row['ref'])] if D[i]['kind']=='B' and i!=k)
    formatted[k,'intro']=text_links(k,row['text'],pool,D,link)
    for title,paras in sections[k].items():
        for ident,_,text,_ in paras:
            def contextual_link(other,label):
                context[other].setdefault((k,title),ident)
                return link(other,label)
            formatted[k,ident]=text_links(k,text,pool,D,contextual_link)

def elsewhere(k):
    if not context[k]:return ''
    parents=collections.defaultdict(list)
    for (parent,heading),ident in context[k].items():
        parents[parent].append(link(parent,heading,anchor='#'+ident))
    rows=''
    for parent in sorted(parents,key=lambda i:(D[i]['kind']!='B',namekey(i))):
        rows+=f'<li>{link(parent)}<small>'+', '.join(parents[parent])+'</small></li>'
    caption='В других статьях · '+str(len(parents))
    if len(parents)>4 or len(context[k])>6:
        return f'<details class="sources elsewhere" id="elsewhere"><summary>{caption}</summary><ul>{rows}</ul></details>'
    return f'<section class="sources elsewhere" id="elsewhere"><h2>В других статьях</h2><ul>{rows}</ul></section>'

def search(big=False):
    ph='Поиск по книгам и статьям' if big else 'Поиск по вики'
    return f'''<form class="search {'big' if big else 'mini'}" role="search" action="search.html">
    <i class="glass" aria-hidden="true"></i><input id="q" type="search" name="q" autocomplete="off" placeholder="{ph}" aria-label="Поиск по вики" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="matches"><kbd>/</kbd>
    <div id="matches" role="listbox" aria-label="Найденные статьи" hidden></div></form>'''
def mark(kind):
    if kind=='save':return '<i class="ribbon" aria-hidden="true"></i>'
    return '<span class="star" aria-hidden="true">✦</span>'
def tab(key,t,active):
    return f'<a href="{key}.html"'+(' aria-current="page"' if key==active else '')+'>'+t+'</a>'
def layout(key,title,main,active='',desc=''):
    home=key=='index'
    logo='<a class="brand" href="index.html"><span aria-hidden="true">✦</span> Фрайвики</a>'
    if not active:active=key
    nav=''.join(tab(i,t,active) for i,t in [('index','Главная'),('books','Книги'),('magic','Магия'),('all','Все статьи'),('about','О вики')])
    body=f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} · Фрайвики</title><meta name="description" content="{h(desc or (title+'. Энциклопедия по книгам Макса Фрая.'))}"><meta name="theme-color" content="#12263c">
<link rel="stylesheet" href="assets/wiki.css?v={styles}"><script id="catalogue" defer src="assets/catalogue.js?v={edition}"></script><script defer src="assets/wiki.js?v={client}"></script></head>
<body data-page="{key}" class="{'home' if home else 'inside'}"><a class="skip" href="#content">К содержанию</a>
<header><div class="wrap top">{logo}<nav aria-label="Основное меню">{nav}</nav>
<div class="tools"><button id="random" title="Случайная статья" aria-label="Случайная статья"><span class="dice" aria-hidden="true">⚄</span><span>Случайная статья</span></button><a class="saved" href="saved.html" aria-label="Закладки" title="Закладки">{mark('save')}<span>Закладки</span></a></div></div></header>
{'' if home else '<div class="sub"><div class="wrap"><a href="index.html">Главная</a><span> / </span><span>'+h(title if key not in D else CATS[D[key]['kind']][1])+'</span>'+search()+'</div></div>'}
<main id="content">{main}</main>
<footer><div class="wrap"><a href="index.html">Фрайвики</a><span>Текстовая энциклопедия · {count(len(D))}</span><a href="about.html#sources">Об источниках</a><a href="#content">Наверх</a></div></footer></body></html>'''
    (OUT/(key+'.html')).write_text(body)
def shelves(limit=None):
    rows=''
    for slug,t,ns in GROUPS[:limit]:
        rows+=f'<a href="books.html#{slug}"><span>{h(t)}</span><i></i><small>{len(ns)}</small></a>'
    return '<div class="shelf">'+rows+'</div>'
def home():
    cats=''.join(f'<a href="{cat(c)}"><strong>{t}</strong><span>{count(len(klist(c)))}</span></a>' for c,(slug,t,word) in CATS.items())
    # A concise reading route across different sections of the wiki.
    featured='e-max'
    over=''.join(link(k) for k in ['e-juffin','e-kettari','m-true'])+'<a href="atlas.html">Путеводитель по городам</a>'
    picks=''
    for k in ['m-obvious','e-kettari','v-beacon']:
        r=D[k]
        lead=re.split(r'(?<=\.) ',r['text'],maxsplit=1)[0]
        picks+=f'<section><p class="eyebrow">{CATS[r["kind"]][2]}</p><h3>{link(k)}</h3><p>{h(lead)}</p></section>'
    main=f'''<section class="hero"><div class="wrap">
    <div class="overline"><i></i>Литературная энциклопедия<i></i></div><h1>Миры Макса Фрая</h1>{search(True)}
    <div class="examples"><span>Например</span>{over}</div></div></section>
    <div class="wrap"><nav class="categories" aria-label="Разделы вики">{cats}</nav>
    <div class="columns focus"><article>
    <div class="rule">Избранная статья</div>
    <h2>{link(featured)}</h2><p class="reading">{formatted[featured,"intro"]}</p>{quote(featured)}
    {link(featured,'Открыть статью','more')}</article>
    <aside><div class="rule">Книжные циклы</div>{shelves(6)}<a class="more" href="books.html">Все книги и сборники</a></aside></div>
    <section class="browse"><div class="rule">С чего начать</div><div class="picks">{picks}</div></section></div>'''
    layout('index','Миры Макса Фрая',main,desc=f'{len(books)} книг, персонажи, локации, магия, предметы и организации. Связанные статьи с цитатами и указателями на текст.')
def category_tabs(active):
    return '<nav class="tabs" aria-label="Категории">'+tab('all','Все статьи',active)+''.join(tab(s,t,active) for s,t,_ in CATS.values())+'</nav>'

def reading_list(items):
    return '<ul class="list two">'+''.join(f'<li>{link(k)}<span>{h(D[books[D[k]["lead"][0][0]]]["title"])}</span></li>' for k in items)+'</ul>'

def magic():
    data=[]
    covered={'m-true','m-obvious'}
    for line in (ROOT/'research/magic-groups.tsv').read_text().splitlines():
        if not line or line.startswith('#'):continue
        slug,title,keys=line.split('|')
        keys=keys.split(',')
        assert not covered.intersection(keys) and all(D[k]['kind']=='M' for k in keys)
        data.append((slug,title,keys))
        covered.update(keys)
    rest=[k for k in klist('M') if k not in covered]
    if rest:data.append(('other','Другие явления',rest))
    jumps=''.join(f'<a href="#{i}">{h(t)}</a>' for i,t,_ in data)
    listing=''
    for i,t,keys in data:
        rows=''
        for k in keys:
            lead=re.split(r'(?<=[.!?]) ',D[k]['text'],1)[0]
            rows+=f'<li>{link(k)}<span>{h(lead)}</span></li>'
        listing+=f'<section id="{i}"><h2>{h(t)} <small>{len(keys)}</small></h2><ul class="list two">{rows}</ul></section>'
    pairs=''
    for k in ['m-true','m-obvious']:
        x=D[k]
        other='Невидимая' if k=='m-true' else 'Бытовая'
        pairs+=f'<section><p class="eyebrow">{other}</p><h2>{link(k)}</h2><p class="reading">{formatted[k,"intro"]}</p></section>'
    body=f'''<div class="wrap directory magic"><h1>Магия <small>{len(klist('M'))}</small></h1>
    {category_tabs('magic')}<div class="pairs">{pairs}</div>
    <p class="reading magic-note">В {link('b1','«Чужаке»')} Макс объясняет разницу между двумя видами магии ещё до рассказа о первом деле. Позже он узнаёт, как меняются законы о колдовстве и почему искусство Тёмного Пути трудно отнести к одной из двух традиций.</p>
    <div class="library"><aside><div class="rule">Темы</div><nav class="routes" aria-label="Темы раздела">{jumps}</nav>
    <div class="rule">Из истории Ехо</div><div class="routes">{''.join(link(k) for k in ('e-code','e-order','e-detectives','e-holomi'))}</div></aside>
    <div>{listing}</div></div></div>'''
    layout('magic','Магия',body,desc='Истинная и Очевидная магия в книгах Макса Фрая. Сердце Мира, ступени Белой и Чёрной магии, Тёмный Путь и заклятия.')

def categories():
    for code,(slug,title,word) in [('A',('all','Все статьи','')),*CATS.items()]:
        if code in ('B','M'):continue
        keys=sorted(D,key=namekey) if code=='A' else klist(code)
        jumps=entries=''
        for letter,ks in itertools.groupby(keys,lambda k:namekey(k)[0].upper()):
            ident='letter'+str(ord(letter))
            jumps+=f'<a href="#{ident}">{h(letter)}</a>'
            lis=''
            for k in ks:
                info=CATS[D[k]['kind']][2] if code=='A' else D[books[D[k]['lead'][0][0]]]['title']
                lis+='<li>'+link(k)+f'<span>{h(info)}</span></li>'
            entries+=f'<section class="letter" id="{ident}"><h2>{h(letter)}</h2><ul class="list">{lis}</ul></section>'
        intro=''
        if code=='L':intro='<a class="guide" href="atlas.html"><strong>Путеводитель по городам</strong><span>Земли Королевства и дальние страны →</span></a>'
        layout(slug,title,f'<div class="wrap directory"><h1>{title} <small>{len(keys)}</small></h1>{category_tabs(slug)}{intro}<nav class="alphabet" aria-label="Алфавит">{jumps}</nav>{entries}</div>','all')

routes=[]
route_for={}
for line in (ROOT/'research/atlas-groups.tsv').read_text().splitlines():
    if not line or line.startswith('#'):continue
    slug,name,keys=line.split('|')
    keys=keys.split(',')
    routes.append((slug,name,keys))
    for k in keys:
        assert k not in route_for,k
        route_for[k]=(slug,name)
assert set(route_for)==set(klist('L')),set(route_for)^set(klist('L'))

def atlas():
    nav=''.join(f'<a href="#{s}">{h(t)}</a>' for s,t,_ in routes)
    directory=''
    for slug,t,ks in routes:
        entries=''
        for k in ks:
            lead=re.split(r'(?<=[.!?]) ',D[k]['text'],1)[0]
            entries+=f'<li>{link(k)}<span>{h(lead)}</span></li>'
        directory+=f'<section id="{slug}"><h2>{h(t)} <small>{len(ks)}</small></h2><ul class="list two">{entries}</ul><a href="#route-menu" class="to-routes">К разделам путеводителя ↑</a></section>'
    body=f'''<div class="wrap directory travel"><div class="meta"><a href="places.html">Локации</a></div>
    <h1>Путеводитель по городам <small>{len(route_for)}</small></h1>
    <p class="reading">В {link('e-echo')} можно пройти от {link('e-comb','Гребня Ехо')} до трактира {link('e-bunba','«Обжора Бунба»')}, а за пределами Королевства — проследить путь поезда Агаты. Для иных мест известны лишь название да короткий рассказ путешественника.</p>
    <div class="library"><aside><details id="route-menu" open><summary class="rule">Разделы путеводителя · {len(routes)}</summary><nav class="routes" aria-label="Разделы путеводителя">{nav}</nav></details><a class="more" href="places.html">Все локации</a></aside><div>{directory}</div></div></div>'''
    layout('atlas','Путеводитель по городам',body,'all')

def library():
    blocks=''
    for slug,t,ns in GROUPS:
        items=''
        for n in ns:
            size=len(unique(back[books[n]]))
            note=count(size,('связанная статья','связанные статьи','связанных статей')) if size else 'Макс Фрай'
            items+=f'<li>{link(books[n])}<span>{note}</span></li>'
        blocks+=f'<section id="{slug}"><h2>{t} <small>{len(ns)}</small></h2><ul class="list two">{items}</ul></section>'
    layout('books','Книги',f'<div class="wrap directory"><h1>Книги <small>{len(books)}</small></h1>{category_tabs("books")}<div class="library"><aside>{shelves()}</aside><div>{blocks}</div></div></div>')

def marked(k):
    n=D[k]['num']
    body=''
    def order(p):return (p<0,abs(p))
    def sort_key(p):return chapter(n,p) or 'Текст книги'
    for title,ps in itertools.groupby(sorted(marks[n],key=order),key=sort_key):
        rows=''
        ps=list(ps)
        for p in ps:
            refs=[]
            for i in unique(marks[n][p]):
                destination=source_dest.get((i,n,p))
                if i==k:
                    if destination:
                        cap=next(t for t,values in sections[k].items() if any(a==destination for a,*_ in values))
                        refs.append(f'<a href="#{destination}">{h(cap)}</a>')
                    else:refs.append('<a href="#intro">О книге</a>')
                else:
                    section='#'+destination if destination else ''
                    item=link(i,anchor=section)
                    if (i,p) in mentions[k]:item+=' <em>упоминание</em>'
                    refs.append(item)
            rows+=f'<li id="{anchor(p)}"><a class="para" href="#{anchor(p)}">{number(p)}</a><span>{", ".join(refs)}</span></li>'
        is_long=len(marks[n])>40
        open_attr='' if is_long else ' open'
        body+=f'<details class="chapter"{open_attr}><summary>{h(title)} <small>{len(ps)}</small></summary><ul>{rows}</ul></details>'
    finder=''
    if len(marks[n])>=8:
        finder='''<div class="finder" id="finder" hidden>
        <label for="passage-filter">Поиск по указателю этой книги</label>
        <input type="search" id="passage-filter" autocomplete="off" placeholder="Имя, глава или номер абзаца">
        <div><output for="passage-filter" id="found" aria-live="polite"></output>
        <button type="button" id="expand-chapters">Раскрыть всё</button></div></div>'''
    return f'''<section class="sources passages" id="sources"><h2>По тексту книги</h2>
    <p class="note">Знак § обозначает <a href="about.html#sources">номер абзаца</a>. По ссылке можно перейти к описанию эпизода в статье.</p>{finder}{body}</section>'''

def cite(book,p,brief=False):
    title=D[books[book]]['title']
    name=number(p)
    tip=h(title+' · '+((chapter(book,p)+' · ') if p>0 and chapter(book,p) else '')+name)
    return f'<a href="{books[book]}.html#{anchor(p)}" title="{tip}" aria-label="{tip}">{abs(p) if brief else name}</a>'

def citations(refs):
    grouped=collections.defaultdict(list)
    for book,p in refs:grouped[book].append(p)
    groups=[]
    for book,ps in grouped.items():
        labels=[]
        for notes,values in itertools.groupby(sorted(set(ps),key=lambda p:(p<0,abs(p))),key=lambda p:p<0):
            labels.append(', '.join(cite(book,p,i>0) for i,p in enumerate(values)))
        groups.append('<span>'+link(books[book])+' '+', '.join(labels)+'</span>')
    return '<p class="cites">'+' '.join(groups)+'</p>'

def sources(k):
    by=collections.defaultdict(lambda:collections.defaultdict(list))
    for n,p in D[k]['ref']:by[n][chapter(n,p)].append(p)
    rows=''
    for n in sorted(by):
        ls=[]
        for t,ps in by[n].items():
            caption=h(t)+' · ' if t and t!='Примечания' else ''
            ls.append(caption+', '.join(cite(n,p,idx>0) for idx,p in enumerate(sorted(set(ps),key=abs))))
        rows+=f'<li>{link(books[n])}<small>'+'<br>'.join(ls)+'</small></li>'
    return '<section class="sources" id="sources"><h2>Источники</h2><ul>'+rows+'</ul></section>'

def more(k):
    if not mentions[k] or D[k]['kind']=='B':return ''
    items=''
    for i,p in sorted(mentions[k]):
        items+='<li>'+link(books[i])+f'<small><a href="{books[i]}.html#{anchor(p)}">{label(i,p)}</a></small></li>'
    return f'<details class="sources"><summary>Указатель упоминаний · {len(mentions[k])}</summary><p class="note">Дополнительные совпадения по именам и названиям в тексте. В списке возможны однофамильцы и упоминания в разговоре.</p><ul>{items}</ul></details>'

def sidebar(k,n):
    r=D[k]
    groups_html=''
    for catcode,(_,heading,_) in CATS.items():
        ks=[i for i in related(k) if D[i]['kind']==catcode]
        if not ks:continue
        show=6 if len(ks)>9 else 9
        group_links=', '.join(link(i) for i in ks[:show])
        if len(ks)>show:
            group_links+='<details><summary>Ещё '+str(len(ks)-show)+'</summary>'+', '.join(link(i) for i in sorted(ks[show:],key=namekey))+'</details>'
        groups_html+=f'<section><h3><a href="{cat(catcode)}">{heading}</a></h3><div>{group_links}</div></section>'
    also=unique(i for i in back[k] if D[i]['kind']=='B' and all(books[book]!=i for book,_ in r['ref']))
    if r['kind']=='B':
        also=unique(i for i in [*also,*r['links']] if D[i]['kind']=='B' and groups[D[i]['num']][0]!=groups[n][0])
    if also:
        groups_html+='<section><h3>Ещё в книгах</h3>'+''.join(link(i,cls='row') for i in also)+'</section>'
    if r['kind']=='B':
        g,t1=groups[n]
        nums=next(ns for s,_,ns in GROUPS if s==g)
        morebooks=[i for i in nums if i!=n]
        if n in (64,71,81,101):morebooks=[i for i in (64,71,81,101) if i!=n]
        if len(morebooks)>8:
            ix=nums.index(n);morebooks=[i for i in nums[max(0,ix-2):ix+4] if i!=n]
        groups_html+='<section><h3><a href="'+grp(n)+'">'+h(t1)+'</a></h3>'+''.join(link(books[i],cls="row") for i in morebooks)+'</section>'
    if not groups_html:
        same=[x for x in related(books[n]) if x!=k]
        if same:groups_html='<section><h3>В этой книге</h3>'+', '.join(link(i) for i in same[:8])+'</section>'
        else:groups_html=f'<section><h3>Книга</h3>{link(books[n])}</section>'
    if r['kind']=='L':
        slug,name=route_for[k]
        groups_html+=f'<section><h3><a href="atlas.html">Путеводитель</a></h3><a href="atlas.html#{slug}">{h(name)}</a></section>'
    return '<aside class="related"><div class="rule">Связанные статьи</div>'+groups_html+'</aside>'

def scene_id(key,caption):
    if caption in published.get(key,{}):return published[key][caption][0]
    return {'Биография':'bio','Характер':'character','Внешность':'appearance','Отношения':'relations',
            'Способности':'abilities','Жители и гости':'people','События':'events',
            'Облик и достопримечательности':'landmarks'}.get(caption,'section-'+new_id(caption))

def contents(k):
    if not sections[k]:return '',''
    jumps=scenes=''
    for title,paras in sections[k].items():
        aid=scene_id(k,title)
        jumps+=f'<li><a href="#{aid}">{h(title)}</a></li>'
        body=''
        for ident,refs,txt,q in paras:
            body+=f'<div class="chunk" id="{ident}"><p class="reading">{formatted[k,ident]}</p>'
            body+=citations(refs)+quotation(q,refs)+'</div>'
        scenes+=f'<section class="scene" id="{aid}"><h2><a href="#{aid}">{h(title)}</a></h2>{body}</section>'
    if context[k]:jumps+='<li><a href="#elsewhere">В других статьях</a></li>'
    caption='По тексту книги' if D[k]['kind']=='B' else 'Источники'
    jumps+=f'<li><a href="#sources">{caption}</a></li>'
    toc='<nav class="toc" aria-label="Содержание статьи"><details open><summary>Содержание</summary><ol>'+jumps+'</ol></details></nav>'
    return toc,scenes

def page(k):
    r=D[k];c=r['kind']
    slug,title,t=CATS[c]
    meta=f'<a href="{cat(c)}">{title}</a>'
    trail=''
    if c=='B':
        n=r['num']
        meta+=f'<b>·</b><a href="{grp(n)}">{h(r["group"])}</a>'
        trail='<p class="by">'+h(r['author'])+'</p>'
    else:
        n,p=r['lead'][0]
        meta+=f'<b>·</b>'+link(books[n])
    toc,scenes=contents(k)
    moredata=''
    if c=='B' and n in DUPLICATES:
        moredata='<p class="note edition">В каталоге объединены два экземпляра этой книги. Ссылки на абзацы даны по одному из них.</p>'
    if k=='b77':
        moredata='''<section class="scene"><h2>В другом издании</h2><p class="reading">В экземпляре из раздела «Сборники» есть ещё три главы. В «Про друзей» рассказчик вспоминает самые нелепые детские дружбы. «Про абрикотин» начинается с отцовской наливки из маленьких абрикосов, которые дома звали жердельками. В «Про девять с половиной Америк» Америка, которую в детстве считали выдумкой взрослых, соседствует с Нью-Йорком 1994 года и с будущим путешествием на машине через весь континент.</p><p class="cites">Второй экземпляр, «Сказки и истории» · § 1262–1264, 1300–1302, 1397, 1421–1422, 1430</p></section><p class="note edition">Ниже указаны абзацы издания «Миры Макса Фрая».</p>'''
    lead_cites=citations(r['lead']) if scenes and (len(r['lead'])>1 or not r['quote']) else ''
    main=f'''<div class="wrap columns page"><article><div class="meta">{meta}</div><h1>{h(r["title"])}</h1>{trail}
        <div class="actions"><button id="save">{mark("save")}<span>В закладки</span></button><button id="copy">Скопировать ссылку</button><span id="feedback" aria-live="polite"></span></div>
        <div id="intro"><p class="reading">{formatted[k,"intro"]}</p>{lead_cites}</div>{quote(k)}{toc}{scenes}{moredata}{elsewhere(k)}{marked(k) if c=='B' else sources(k)}{more(k)}</article>
        {sidebar(k,n)}</div>'''
    layout(k,r['title'],main,{'B':'books','M':'magic'}.get(c,'all'),r['text'][:175])

def extra():
    for k,title in [('search','Результаты поиска'),('saved','Закладки')]:
        layout(k,title,f'<section class="wrap directory"><h1>{title}</h1><p id="status" role="status"></p><nav id="filters" aria-label="Фильтр по категориям"></nav><ul id="results" class="list two"></ul><noscript>Для этой функции нужен JavaScript. <a href="all.html">Алфавитный указатель</a> доступен и без него.</noscript></section>')
    about=f'''<article class="wrap about"><h1>О вики</h1>
    <p>«Фрайвики» — читательская энциклопедия по книгам Макса Фрая. В ней {count(len(D))}, из них {len(books)} посвящены книгам и отдельным текстам. Здесь можно проследить судьбу персонажа, вспомнить название трактира или узнать, в каких книгах встречался знакомый предмет. В статьях раскрываются сюжетные повороты.</p>
    <h2 id="sources">Как найти источник</h2>
    <p>После каждого разбора указаны книга и номера абзацев. Например, <a href="b1.html#p28">«Чужак», § 28</a> ведёт к месту в указателе книги. Там перечислены статьи, в которых разобран эпизод. Ссылка ведёт к соответствующему фрагменту статьи. Если в названии раздела стоит «Примечания», номер относится к авторской сноске.</p>
    <p>Нумерация начинается с единицы в первой части FB2 с текстом книги. Считаются непустые абзацы, строки заголовков, подзаголовки, стихотворные строки и подписи. Оформление и сноски в отдельных разделах в этот счёт не входят. В другом издании номера могут отличаться.</p>
    <p>В длинных указателях есть собственный поиск. Введите имя, название главы или номер абзаца. Например, в <a href="b5.html#sources">«Наваждениях»</a> по запросу «Шухша» можно найти участников каравана, а по номеру 1843 — историю о том, как река поблагодарила капитана. Нажмите Enter, чтобы перейти к первому совпадению, или Esc, чтобы снять фильтр.</p>
    <p>Короткие цитаты выделены курсивом и сверены с текстом. Если персонажи по-разному вспоминают событие или расходятся в объяснениях, в статье можно сравнить их версии. Так, описание <a href="m-speech.html">Безмолвной речи</a> в «Чужаке» и примечание в «Обжоре-хохотуне» указывают разные ступени Белой магии.</p>
    <p>Раздел «В других статьях» ведёт к конкретным эпизодам. В длинных списках можно искать по названию статьи или раздела. Например, со страницы героя можно перейти к рассказу о нём в биографии друга или в описании места их встречи.</p>
    <p>В трёх циклах Ехо и в «Тяжёлом свете Куртейна» есть также автоматический указатель упоминаний. Он показывает дополнительные совпадения по именам и названиям. В их числе могут быть однофамильцы и упоминания в разговоре.</p>
    <h2>Состав библиотеки</h2>
    <p>В каталоге остались тексты, у которых единственным автором указан Макс Фрай. Коллективные антологии, книги в соавторстве и произведения других писателей в каталог не входят. В сборниках разобраны выбранные рассказы. Повторные экземпляры одной книги объединены. Два варианта финала «Тяжёлого света Куртейна» и обе версии «Гнёзд Химер» можно открыть по отдельности.</p>
    <p><a href="atlas.html">Путеводитель по городам</a> собирает рассказы о местах, их жителях и событиях. В разделе <a href="magic.html">«Магия»</a> есть статьи об Истинной и Очевидной магии, об отдельных способностях, заклятиях и ограничениях Кодекса Хрембера.</p>
    <h2>Поиск и закладки</h2><p>Нажмите <kbd>/</kbd>, чтобы перейти к поиску. Он учитывает варианты имён, названия циклов и текст статей. Буквы «е» и «ё» равнозначны. Закладки хранятся в этом браузере.</p>
    </article>'''
    layout('about','О вики',about)
def main():
    for k in D:format_article(k)
    home();library();categories();magic();atlas();extra()
    index=[]
    for k,r in D.items():
        page(k)
        label=CATS[r['kind']][2]
        book=r.get('group') or D[books[r['lead'][0][0]]]['title']
        desc=' · '.join([label,book])
        text=[['intro',r['text']+' '+r['quote']]]
        for heading,paras in sections[k].items():
            for ident,_,txt,q in paras:
                text.append([ident,heading+' — '+txt+(' «'+q+'»' if q else '')])
        index.append([k,r['title'],desc,' '.join(unique(r['alias']+FORMS[k]+[r.get('author','')])),text,r['kind']])
    catalog=[r[:4]+['',r[5]] for r in index]
    bodies={r[0]:r[4] for r in index}
    for path,var,data in [('catalogue','entries',catalog),('index','articleBodies',bodies)]:
        (OUT/'assets'/f'{path}.js').write_text('window.'+var+'='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
    # Prune only pages written by this generator, identified by their own page key.
    fixed={'index','search','about','saved','all','atlas',*(slug for slug,_,_ in CATS.values())}
    for path in OUT.glob('*.html'):
        if path.stem not in D and path.stem not in fixed:
            old=path.read_text()
            if f'<body data-page="{path.stem}"' in old and '· Фрайвики</title>' in old:
                path.unlink()
    print(len(D),'entries',collections.Counter(d['kind'] for d in D.values()))
if __name__=='__main__':main()
