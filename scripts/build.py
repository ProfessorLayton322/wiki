"""Generate independent HTML pages. Publishing needs only the docs directory."""
import json,re,collections,itertools
from html import escape as h
from catalogue import ROOT,CATS,GROUPS,DUPLICATES,records,episodes

OUT=ROOT/'docs'
OUT.mkdir(exist_ok=True)
D=episodes(records())
S={int(k):v for k,v in json.loads((ROOT/'research'/'references.json').read_text()).items()}
groups={i:(slug,name) for slug,name,ns in GROUPS for i in ns}
books={}
for line in (ROOT/'research'/'books.tsv').read_text().splitlines():
    n,title,author=line.split('\t')
    n=int(n)
    books[n]='b'+str(n)
    D[books[n]].update(title=title,author=author,num=n,group=groups[n][1])
assert set(S)==set(groups)==set(books) and sum(x['kind']=='B' for x in D.values())==len(books)
back=collections.defaultdict(list)
marks=collections.defaultdict(lambda: collections.defaultdict(list))
mentions=collections.defaultdict(list)
for key,r in D.items():
    for k in r['links']:
        assert k in D and key!=k,(key,k)
        back[k].append(key)
    for n,p in r['ref']:
        assert str(p) in S[n][0],(n,p,key)
        if r['kind']!='B':back[books[n]].append(key)
        marks[n][p].append(key)
for n,(labels,found) in S.items():
    for k,p in found.items():
        if k not in back[books[n]] and k not in D[books[n]]['links']:
            mentions[k].append((n,p))
            mentions[books[n]].append((k,p))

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
def label(n,p):
    t=S[n][0][str(p)]
    if norm(t)==norm(D[books[n]]['title']) or t.lower() in ['хроники ехо','макс фрай','фрай максим']: t=''
    return (h(t)+' · ' if t else '')+f'§ {p}'
def quote(k):
    r=D[k]
    if not r['quote']:return ''
    n,p=r['ref'][0]
    b=books[n]
    ref=f'<a href="{b}.html#p{p}">{h(D[b]["title"])} <span>· {label(n,p)}</span></a>'
    return '<figure><blockquote>'+h(r['quote'])+'</blockquote><figcaption>'+ref+'</figcaption></figure>'
# Explicit inflections supplement the names in the article database.
EXTRA={'b1':'Чужака|Чужаке','b2':'Волонтёрах вечности','b14':'Неуловимом Хаббе Хэне','b15':'Вороне на мосту','b17':'Обжоре-хохотуне','b21':'Мастере ветров и закатов','e-sword':'меча Короля Мёнина','e-firebook':'Книгу Огненных Страниц','e-maze':'Лабиринтом Мёнина|Лабиринте Мёнина','e-echo':'Ехо','e-dark':'Тёмную Сторону','e-numbana':'Нумбане','e-bridge':'моста Кулуга Менончи','e-arvaroh':'Арварохе|Арвароха','e-agata':'Агаты','e-mahi':'Махи Аинти','e-pots':'улицы Медных Горшков','e-swamp':'Гугландских топей','e-iafah':'Иафахе|Иафаха','e-harumba':'Харумбу|Харумбе','e-anchifa':'Анчифе|Анчифы','e-max':'Макса|Максу|Максом|Максе|Макс','e-juffin':'Джуффина Халли|Джуффином Халли|Джуффину Халли|Джуффина|Джуффином|Джуффину',
'e-shurf':'Шурфа|Шурфом|Шурфу|Шурфа Лонли-Локли|Шурфом Лонли-Локли','e-kofa':'Кофы Йоха|Кофой Йохом|Кофе Йоху|Кофу Йоха|Кофой|Кофу|Кофы',
'e-house':'Доме у Моста|Дома у Моста|Дому у Моста','e-kamra':'камры|камру|камрой','e-nuflin':'Нуфлина|Нуфлином|Нуфлину',
'e-detectives':'Малого Тайного Сыскного Войска|Тайного Сыска|Тайном Сыске|Тайному Сыску|Тайным Сыском',
'e-kingdom':'Соединённого Королевства|Соединённом Королевстве','e-order':'Ордена Семилистника|Ордене Семилистника',
'e-bunba':'Обжоре Бунбе|Обжору Бунбу','e-code':'Кодекса Хрембера','e-amo':'амобилера|амобилере|амобилером',
'v-curtain':'Тони Куртейна|Тони Куртейну|Тони Куртейном','v-beacon':'Маяке|Маяка|Маяку','k-key':'ключом из жёлтого металла',
'e-bubuta':'Бубуты Боха|Бубуты|Бубуту|Бубуте','e-loyso':'Лойсо Пондохве|Лойсо Пондохвы','e-nummi':'Нумминориха|Нумминориху'}
def prose(k,part=None):
    r=D[k]
    pool=related(k)
    if r['kind']!='B':
        pool+=unique(books[n] for n,p in r['ref'])
    aliases={}
    for other in pool:
        x=D[other]
        for alias in [x['title'],*x['alias'],*EXTRA.get(other,'').split('|')]:
            a=norm(alias)
            if len(a)>=3:aliases.setdefault(a,other)
    text=part or r['text']
    # Preserve the written case, ё and punctuation, link the first mention.
    used=set()
    if not aliases:return h(text)
    pattern='|'.join(re.escape(a).replace('е','[её]') for a in sorted(aliases,key=len,reverse=True))
    out='';pos=0
    for m in re.finditer(r'(?<![\w-])(?:'+pattern+r')(?![\w-])',text,re.I):
        other=aliases[norm(m[0])]
        if other in used:continue
        if D[other]['kind']=='B' and (not m.start() or text[m.start()-1]!='«'):continue
        if other=='e-max' and text[m.end():].startswith(' Фра'):continue
        used.add(other)
        out+=h(text[pos:m.start()])+link(other,m[0])
        pos=m.end()
    return out+h(text[pos:])

def search(big=False):
    ph='Поиск по книгам и статьям' if big else 'Поиск по вики'
    return f'''<form class="search {'big' if big else 'mini'}" role="search" action="search.html">
    <i class="glass" aria-hidden="true"></i><input id="q" type="search" name="q" autocomplete="off" placeholder="{ph}" aria-label="Поиск по вики" aria-controls="matches"><kbd>/</kbd>
    <div id="matches" hidden></div></form>'''
def mark(kind):
    if kind=='save':return '<i class="ribbon" aria-hidden="true"></i>'
    return '<span class="star" aria-hidden="true">✦</span>'
def tab(key,t,active):
    return f'<a href="{key}.html"'+(' aria-current="page"' if key==active else '')+'>'+t+'</a>'
def layout(key,title,main,active='',desc=''):
    home=key=='index'
    logo='<a class="brand" href="index.html"><span aria-hidden="true">✦</span> Фрайвики</a>'
    if not active:active=key
    nav=''.join(tab(i,t,active) for i,t in [('index','Главная'),('books','Книги'),('all','Все статьи'),('about','О вики')])
    body=f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} · Фрайвики</title><meta name="description" content="{h(desc or (title+'. Энциклопедия по книгам Макса Фрая.'))}"><meta name="theme-color" content="#12263c">
<link rel="stylesheet" href="assets/wiki.css"><script defer src="assets/index.js"></script><script defer src="assets/wiki.js"></script></head>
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
    over=''.join(link(k) for k in ['e-juffin','e-kettari','e-kamra','b1'])
    picks=''
    for k in ['e-kettari','v-beacon','k-key']:
        r=D[k]
        lead=re.split(r'(?<=\.) ',r['text'],maxsplit=1)[0]
        picks+=f'<section><p class="eyebrow">{CATS[r["kind"]][2]}</p><h3>{link(k)}</h3><p>{h(lead)}</p></section>'
    main=f'''<section class="hero"><div class="wrap">
    <div class="overline"><i></i>Литературная энциклопедия<i></i></div><h1>Миры Макса Фрая</h1>{search(True)}
    <div class="examples"><span>Например</span>{over}</div></div></section>
    <div class="wrap"><nav class="categories" aria-label="Разделы вики">{cats}</nav>
    <div class="columns focus"><article>
    <div class="rule">Избранная статья</div>
    <h2>{link(featured)}</h2><p class="reading">{prose(featured)}</p>{quote(featured)}
    {link(featured,'Открыть статью','more')}</article>
    <aside><div class="rule">Книжные циклы</div>{shelves(6)}<a class="more" href="books.html">Все книги и сборники</a></aside></div>
    <section class="browse"><div class="rule">Другие статьи</div><div class="picks">{picks}</div></section></div>'''
    layout('index','Миры Макса Фрая',main,desc=f'{len(books)} книг, персонажи, локации, предметы и организации. Связанные статьи с цитатами и указателями на текст.')
def category_tabs(active):
    return '<nav class="tabs" aria-label="Категории">'+tab('all','Все статьи',active)+''.join(tab(s,t,active) for s,t,_ in CATS.values())+'</nav>'
def categories():
    for code,(slug,title,word) in [('A',('all','Все статьи','')),*CATS.items()]:
        if code=='B':continue
        keys=sorted(D,key=namekey) if code=='A' else klist(code)
        jumps=entries=''
        for letter,ks in itertools.groupby(keys,lambda k:namekey(k)[0].upper()):
            ident='letter'+str(ord(letter))
            jumps+=f'<a href="#{ident}">{h(letter)}</a>'
            lis=''
            for k in ks:
                info=CATS[D[k]['kind']][2] if code=='A' else D[books[D[k]['ref'][0][0]]]['title']
                lis+='<li>'+link(k)+f'<span>{h(info)}</span></li>'
            entries+=f'<section class="letter" id="{ident}"><h2>{h(letter)}</h2><ul class="list">{lis}</ul></section>'
        layout(slug,title,f'<div class="wrap directory"><h1>{title} <small>{len(keys)}</small></h1>{category_tabs(slug)}<nav class="alphabet" aria-label="Алфавит">{jumps}</nav>{entries}</div>','all')
def library():
    blocks=''
    for slug,t,ns in GROUPS:
        items=''.join(f'<li>{link(books[n])}<span>{h(D[books[n]]["author"])}</span></li>' for n in ns)
        blocks+=f'<section id="{slug}"><h2>{t} <small>{len(ns)}</small></h2><ul class="list two">{items}</ul></section>'
    layout('books','Книги',f'<div class="wrap directory"><h1>Книги <small>{len(books)}</small></h1>{category_tabs("books")}<div class="library"><aside>{shelves()}</aside><div>{blocks}</div></div></div>')
def marked(k):
    r=D[k]
    n=r['num']
    body=''
    for p,keys in sorted(marks[n].items()):
        joined=', '.join(link(i) if i!=k else 'Цитата из книги' if r['quote'] else 'О книге' for i in unique(keys))
        body+=f'<li id="p{p}"><small>{label(n,p)}</small><span>{joined}</span></li>'
    return '<section class="sources"><h2>По тексту книги</h2><p class="note">Знак § обозначает <a href="about.html#sources">номер абзаца</a> в этом издании.</p><ul>'+body+'</ul></section>'
def sources(k):
    r=D[k]
    by=collections.defaultdict(lambda:collections.defaultdict(list))
    for n,p in r['ref']:by[n][S[n][0][str(p)]].append(p)
    rows=''
    for n,labels in by.items():
        ls=[]
        for t,ps in labels.items():
            caption=h(t)+' · ' if t and norm(t)!=norm(D[books[n]]['title']) and t.lower() not in ['хроники ехо','макс фрай'] else ''
            ls.append(caption+', '.join(link(books[n],f'§ {p}',anchor='#p'+str(p)) for p in sorted(set(ps))))
        rows+=f'<li>{link(books[n])}<small>'+'<br>'.join(ls)+'</small></li>'
    return '<section class="sources"><h2>Источники</h2><ul>'+rows+'</ul></section>'
def more(k):
    if not mentions[k]:return ''
    isbook=k in books.values()
    items=''
    for i,p in sorted(mentions[k],key=lambda t:t[1] if isbook else t[0]):
        if isbook:
            target=i
            note=label(D[k]['num'],p)
        else:
            target=books[i]
            note=label(i,p)
        items+='<li>'+link(target)+f'<small>{note}</small></li>'
    return f'<details class="sources"><summary>Указатель упоминаний · {len(mentions[k])}</summary><p class="note">Дополнительные совпадения по именам и названиям в тексте. В списке возможны однофамильцы и упоминания в разговоре.</p><ul>{items}</ul></details>'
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
        n,p=r['ref'][0]
        meta+=f'<b>·</b>'+link(books[n])
    grouped=''
    for catcode,(_,heading,_) in CATS.items():
        ks=[i for i in related(k) if D[i]['kind']==catcode]
        if ks:
            group_links=', '.join(link(i) for i in ks[:8])
            if len(ks)>8:
                group_links+='<details><summary>Ещё '+str(len(ks)-8)+'</summary>'+', '.join(link(i) for i in ks[8:])+'</details>'
            grouped+=f'<section><h3><a href="{cat(catcode)}">{heading}</a></h3><div>{group_links}</div></section>'
    also=unique(i for i in back[k] if D[i]['kind']=='B' and all(books[book]!=i for book,_ in r['ref']))
    if also:
        grouped+='<section><h3>Ещё в книгах</h3>'+''.join(link(i,cls='row') for i in also)+'</section>'
    scenes=''
    for caption,refs,text in r.get('episodes',[]):
        cites=' · '.join(link(books[book],D[books[book]]['title']+' § '+str(para),anchor='#p'+str(para)) for book,para in refs)
        scenes+=f'<section class="scene"><h2>{h(caption)}</h2><p class="reading">{prose(k,text)}</p><p class="cites">{cites}</p></section>'
    if c=='B':
        g,t1=groups[n]
        nums=next(ns for s,_,ns in GROUPS if s==g)
        morebooks=[i for i in nums if i!=n]
        if n>63 and n in (64,71,81,101): morebooks=[i for i in (64,71,81,101) if i!=n]
        if len(morebooks)>8:
            ix=nums.index(n);morebooks=[i for i in nums[max(0,ix-2):ix+4] if i!=n]
        grouped+='<section><h3><a href="'+grp(n)+'">'+h(t1)+'</a></h3>'+''.join(link(books[i],cls="row") for i in morebooks)+'</section>'
    if not grouped:
        same=[x for x in related(books[n]) if x!=k]
        grouped='<section><h3>В этой книге</h3>'+', '.join(link(i) for i in same[:8])+'</section>'
    moredata=''
    if c=='B' and n in DUPLICATES:
        moredata='<p class="note edition">В каталоге объединены два экземпляра этой книги. Ссылки на абзацы даны по одному из них.</p>'
    if k=='b57':
        moredata='<p class="note edition">В этом экземпляре после заголовка последнего рассказа Ольги Морозовой осталась только точка. Содержание рассказа в статье не приводится.</p>'
    if k=='b77':
        moredata='''<section class="scene"><h2>В другом издании</h2><p class="reading">В экземпляре из раздела «Сборники» есть ещё три главы. В «Про друзей» рассказчик вспоминает самые нелепые детские дружбы. «Про абрикотин» начинается с отцовской наливки из маленьких абрикосов, которые дома звали жердельками. В «Про девять с половиной Америк» Америка, которую в детстве считали выдумкой взрослых, соседствует с Нью-Йорком 1994 года и с будущим путешествием на машине через весь континент.</p><p class="cites">Второй экземпляр, «Сказки и истории» · § 1262–1264, 1300–1302, 1397, 1421–1422, 1430</p></section><p class="note edition">Ниже указаны абзацы издания «Миры Макса Фрая».</p>'''
    main=f'''<div class="wrap columns page"><article><div class="meta">{meta}</div><h1>{h(r["title"])}</h1>{trail}
        <div class="actions"><button id="save">{mark("save")}<span>В закладки</span></button><button id="copy">Скопировать ссылку</button><span id="feedback" aria-live="polite"></span></div>
        <p class="reading">{prose(k)}</p>{quote(k)}{scenes}{moredata}{marked(k) if c=='B' else sources(k)}{more(k)}</article>
        <aside class="related"><div class="rule">Связанные статьи</div>{grouped}</aside></div>'''
    layout(k,r['title'],main,'books' if c=='B' else 'all',r['text'][:175])
def extra():
    for k,title in [('search','Результаты поиска'),('saved','Закладки')]:
        layout(k,title,f'<section class="wrap directory"><h1>{title}</h1><p id="status" role="status"></p><ul id="results" class="list two"></ul><noscript>Для этой функции нужен JavaScript. <a href="all.html">Алфавитный указатель</a> доступен и без него.</noscript></section>')
    about=f'''<article class="wrap about"><h1>О вики</h1>
    <p>«Фрайвики» — читательская энциклопедия по книгам Макса Фрая и связанным с ними сборникам. В ней {count(len(D))}, из них {len(books)} посвящены книгам и отдельным текстам. Здесь можно проследить судьбу персонажа, вспомнить название трактира или узнать, в каких книгах встречался знакомый предмет. В статьях раскрываются сюжетные повороты.</p>
    <h2 id="sources">Как найти источник</h2>
    <p>Статьи написаны по основному тексту книг. Цитаты выделены курсивом и сверены с изданиями FB2. После названия книги указаны раздел, если он размечен, и номер абзаца. Например, <a href="b1.html#p28">«Чужак», § 28</a> ведёт к месту в указателе, откуда можно перейти к статьям об этом эпизоде.</p>
    <p>Нумерация начинается с единицы в первой части FB2 с текстом книги. Считаются непустые абзацы, строки заголовков, подзаголовки, стихотворные строки и подписи. Оформление и сноски в отдельных разделах в счёт не входят. В другом издании номера могут отличаться.</p>
    <p>«Источники» указывают на эпизоды, использованные в статье. В трёх циклах Ехо и в «Тяжёлом свете Куртейна» есть также автоматический указатель упоминаний. Он показывает дополнительные совпадения по именам и названиям без оценки роли в сюжете.</p>
    <h2>Состав библиотеки</h2>
    <p>Из каталога исключены «Сказки старого Вильнюса». Повторные экземпляры одной книги объединены. Два варианта финала «Тяжёлого света Куртейна» и обе версии «Гнёзд Химер» можно открыть по отдельности. Названия разделов каталога помогают ориентироваться в собрании.</p>
    <p>В антологиях есть рассказы разных авторов. Отдельно собраны <a href="books.html#authors">«Лабиринты Макса Фрая»</a> с книгами других писателей. В статьях разобраны выбранные герои и эпизоды. Сторонние путеводители и пересказы не использовались.</p>
    <h2>Поиск и закладки</h2><p>Нажмите <kbd>/</kbd>, чтобы перейти к поиску. Он учитывает варианты имён, названия циклов и текст статей. Буквы «е» и «ё» равнозначны. Закладки хранятся в этом браузере.</p>
    </article>'''
    layout('about','О вики',about)
def main():
    home();library();categories();extra()
    index=[]
    for k,r in D.items():
        page(k)
        label=CATS[r['kind']][2]
        book=r.get('group') or D[books[r['ref'][0][0]]]['title']
        desc=' · '.join([label,book])
        index.append([k,r['title'],desc,' '.join(r['alias']+[r.get('author','')]),r['text']+' '+' '.join(text for _,_,text in r.get('episodes',[]))])
    (OUT/'assets'/'index.js').write_text('window.entries='+json.dumps(index,ensure_ascii=False,separators=(',',':'))+';\n')
    print(len(D),'entries',collections.Counter(d['kind'] for d in D.values()))
if __name__=='__main__':main()
