"""Conservative phrase matching. Only editorially related articles may become links."""
import re
from collections import defaultdict
from functools import lru_cache
from html import escape
from catalogue import ROOT

FORMS=defaultdict(list)
for row in (ROOT/'research/forms.tsv').read_text().splitlines():
    if not row or row.startswith('#'):continue
    key,*forms=row.split('|')
    FORMS[key].extend(forms)

def canon(s):
    return s.strip(' «»').lower().replace('ё','е')

# Do not link stand-alone adjectives and other ambiguous fragments of a title.
AMBIGUOUS={'истинная','невидимая','очевидная','черная','белая','часы','станция','мастер','парк',
           'господин','погода','организация','король','друг','зверь','край','начальник','герой','призрак',
           'максим','зеркало','столица','свет','слово','мысль','девочка','хозяин','полицейский','рука',
           'небо','человек','дом','домой','макса фрая','путь','первый','вечер','меч','ключ','книга'}
LABELS=re.compile(r'^(?:Сэр|Леди|Мадам|Магистр|Мастер) ')
CAPS={'второй','второго','второму','вторым','город','города','городу','городе','городом','тень','тени','тенью','другая сторона','другой стороне','другую сторону','маяк','ворона','смотритель',
      'лёд','лед','зов','дождь','площадь','трактир','земля','море','астра','сердце мира','орден','куртейн'}

@lru_cache(maxsize=2048)
def matcher(choices):
    if not choices:return None
    pattern='|'.join(re.escape(a).replace('е','[её]') for a in sorted(choices,key=len,reverse=True))
    return re.compile(r'(?<![\w-])(?:'+pattern+r')(?![\w-])',re.I)

def text_links(key,text,pool,entries,link):
    aliases=defaultdict(list)
    for other in pool:
        x=entries[other]
        bases=[x['title'],*x['alias'],*FORMS[other]]
        if x['kind']=='P':
            bases.append(LABELS.sub('',x['title']))
        for alias in bases:
            a=canon(alias)
            if len(a)>=3 and a not in AMBIGUOUS and other not in aliases[a]:aliases[a].append(other)
    regex=matcher(tuple(aliases))
    if not regex:return escape(text)
    used=set()
    out='';pos=0
    for m in regex.finditer(text):
        k=canon(m[0])
        if k in CAPS and m[0][0].islower():continue
        choice=aliases[k]
        is_title=bool(m.start() and text[m.start()-1]=='«')
        # A ship and a person share this name. Only the ship is quoted.
        if k in ('айса','айсы','айсе','айсу','айсой'):
            wanted='e-aisa-ship' if is_title else 'e-aisa'
            if wanted not in choice:continue
            choice=[wanted]
        # A book and a place may have the same title. Resolve book links only in quotation marks.
        choice=sorted(choice,key=lambda t:(entries[t]['kind']=='B')!=is_title)
        other=choice[0]
        if entries[other]['kind']=='B' and not is_title:continue
        if other=='e-cats' and not is_title:
            # Two pets share their names with the inn. The inn is always in guillemets.
            for word in re.finditer(r'(?<![а-яё])(?:Армстронг[а-яё]*|Элл[а-яё]+)(?![а-яё])',m[0]):
                animal='e-armstrong' if word[0].startswith('Армстронг') else 'e-ella'
                if animal==key or animal in used or animal not in entries:continue
                used.add(animal)
                out+=escape(text[pos:m.start()+word.start()])+link(animal,word[0])
                pos=m.start()+word.end()
            continue
        if other in used:continue
        if other=='e-odin' and k=='один' and not is_title and re.match(r' (?:из|за|в|раз|только|человек)\b',text[m.end():]):continue
        if other=='e-max' and re.match(r'\s+Фра[йяюе]',text[m.end():]):continue
        if entries[other]['kind']=='P' and m[0][0].islower():continue
        # The younger son is normally known by his surname alone. The surname
        # in his father’s or brothers’ full name should never point at him.
        if other=='e-kiba' and re.match(r'\s+Кимар',text[m.end():]):continue
        if other=='e-nanka' and re.match(r'\s+Вирайд',text[m.end():]):continue
        if other=='e-melifaro' and re.search(r'(?:Анчиф|Манг|Бахб)(?:[аеуыи]|ой) $',text[:m.start()]):continue
        if other=='e-filo' and k=='фило' and not is_title:continue
        used.add(other)
        out+=escape(text[pos:m.start()])+link(other,m[0])
        pos=m.end()
    return out+escape(text[pos:])
