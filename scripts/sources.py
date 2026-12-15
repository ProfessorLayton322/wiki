"""Optional local audit of the bibliography. No book text is written to the site."""
import re, json, hashlib, collections
from catalogue import ROOT, DUPLICATES, records, episodes
from lxml import etree

def read_fb2(path):
    parser=etree.XMLParser(recover=True,resolve_entities=False,no_network=True,huge_tree=True)
    root=etree.fromstring(path.read_bytes(),parser)
    for node in root.iter():
        if isinstance(node.tag,str): node.tag=node.tag.split('}')[-1]
    result=[]
    for node in root.find('body').iter('p','subtitle','v','text-author'):
        s=' '.join(''.join(node.itertext()).replace('\xad','').split())
        if s: result.append(('# ' if node.getparent().tag=='title' or node.tag=='subtitle' else '')+s)
    return result

# Use full names or distinctive phrases only, within the respective cycles.
names={
'e-juffin':'Джуффин', 'e-max':r'с[еэ]р(?:а|ом|у|е)? Макс', 'e-melifaro':'Мелифаро',
'e-melamori':'Меламори','e-shurf':'Лонли-Локли|Шурф','e-luukfi':'Луукфи',
'e-echo':r'Ехо\b', 'e-kofa':r'Коф[аыеуой]+ Йох','e-nummi':'Нумминорих',
'e-anchifa':'Анчиф','e-gurig7':r'Гуриг[ауе]? VII\b','e-gurig8':r'Гуриг[ауе]? VIII\b',
'e-sotofa':'Сотоф','e-mahi':'Махи Аинти','e-bubuta':'Бубут','e-kurush':'Куруш',
'e-huf':r'Хуф(?!ф)','e-tehhi':'Теххи','e-kimpa':'Кимп','e-trisha':'Триш[ауеойи]',
'e-bunba':'Бунб','e-grounds':r'Кофейн\w+ гущ','e-house':r'Дом(?:а|у|ом|е)? у Моста',
'e-detectives':r'Тайн\w+ Сыск','e-order':r'Орден\w* Семилистника','e-nuflin':'Нуфлин',
'e-iafah':'Иафах','e-ice':r'Орден\w* Ледяной Руки','e-cup':r'Орден\w* Дырявой Чаши',
'e-grass':r'Орден\w* Пота[её]нной Травы','e-mirrors':r'Орден\w* Реш[её]ток и Зеркал',
'e-murimah':'Муримах','e-arvaroh':'Арварох','e-ugur':'Угурбад','e-loyso':'Лойсо',
'e-kingdom':r'Соедин[её]нн\w+ Королевств','e-kettari':r'Кеттари\b','e-holomi':'Холоми',
'e-river':'Хурон','e-coins':'Старых Монеток','e-clouds':'Хмурых Туч','e-comb':'Гребень Ехо',
'e-square':'Побед Гурига','e-pots':'Медных Горшков','e-gloom':'Мрачных Дверей',
'e-vuk':r'графств\w* Вук','e-tulan':'Тулан','e-sallari':'Свет Саллари','e-bubble':r'улиц\w* Пузырей',
'e-kamra':'камр[уыеаой]','e-loohi':'лоохи','e-amo':'амобилер','e-bridge':'Кулуга Менончи',
'e-maze':r'Лабиринт\w* М[её]нина','e-dark':r'Т[её]мн\w+ Сторон','e-crow':r'Орден\w* Водяной Вороны',
'e-timebridge':r'Мост\w* Времени','e-cats':'Армстронг и Элла','e-gazhin':'Гажин','e-menin':'М[её]нин',
'e-butterfly':r'Орден\w* Спящей Бабочки','e-code':r'Кодекс\w* Хрембер',
'v-curtain':'Тони Куртейн','v-stefan':'Стефан','v-nehisi':'Нёхиси','v-eva':'Эв[ауеыой]',
'v-kara':r'Кар[аеуы]\b','v-hanna':'Ханна-Лор','v-edo':r'Эдо\b','v-other':r'Друг(?:ой|ую|ая) Сторон',
'v-lucy':r'Люси\b','v-edgar':'Блетти Блис|Эдгар','v-ena':r'Эн[аеуы]\b',
'v-jeanne':'Жанн','v-kvitni':'Квитни','v-cyrus':'Сайрус','v-ellival':'Элливал',
'v-beacon':'Маяк','v-uzupis':'Ужупис','v-sabina':'Сабин','v-border':r'Граничн\w+ (?:полици|отдел)',
'v-vilnius':'Вильнюс','v-hans':r'Ганс[аеуо]?\b','v-algis':'Альгис',
'v-jurgis':'Юргис','v-porog':r'жрец\w* Порога|культ\w* Порога',
}
def nearest_titles(n, lines):
    headings={}
    last=''
    for i,line in enumerate(lines,1):
        if line.startswith('# ') and re.search(r'[A-Za-zА-Яа-яЁё0-9]',line):
            s=re.sub(r'\[\d+\]','',line[2:]).strip()
            if len(s)<115 and not re.search(r'из сборника|^Макс(?:им)? Фрай$|^Фрай Максим$|^Составитель',s,re.I):
                last=s.capitalize() if s.isupper() else s
        if n==60 and i in [3,1164]: last=line
        if n in [41,42] and line.startswith('# ') and re.search(r'\d{4} года',line):last=headings.get(i-1,'')+' · '+line[2:]
        headings[i]=last if i>2 else ''
    return headings

def fingerprint(s):
    return hashlib.sha256(re.sub('[^а-яa-z]','',s.lower().replace('ё','е')).encode()).digest()

def audit():
    files=sorted((ROOT/'Книги и краткие содержания').rglob('*.fb2'))
    assert len(files)==122, 'Нужен исходный набор FB2'
    data=episodes(records())
    verified={}
    excluded=set()
    for path in files[29:36]:
        assert 'Сказки старого Вильнюса' in str(path)
        # Exclusion fingerprints only. Excluded files do not enter the index.
        excluded.update(fingerprint(s) for s in read_fb2(path) if len(s)>90)
    for n,path in enumerate(files,1):
        if n in range(30,37) or n in DUPLICATES.values(): continue
        lines=read_fb2(path)
        labels=nearest_titles(n,lines)
        refs={}
        for k,r in data.items():
            for idx,(book,p) in enumerate(r['ref']):
                if book!=n:continue
                q=r['quote'] if idx==0 else ''
                assert q in lines[p-1], (k,n,p,q)
                assert len(q.split())<=15,(k,q)
                if len(lines[p-1])>90 and fingerprint(lines[p-1]) in excluded:
                    print('Check overlap',k,n,p,labels[p])
                refs[str(p)]=labels[p]
        found={}
        if n in [*range(1,9),*range(12,20),*range(21,29),*range(37,43)]:
            # Secondary index. Only the paragraph number of the first matching passage is stored.
            for k,pattern in names.items():
                if k not in data or (k.startswith('v')!=(n>=37)):continue
                regex=re.compile(r'\b(?:'+pattern+')')
                hits=[i for i,line in enumerate(lines,1) if not line.startswith('# ') and regex.search(line)]
                if len(hits)>=2:
                    p=hits[0]
                    found[k]=p
                    refs[str(p)]=labels[p]
        verified[n]=[refs,found]
    (ROOT/'research'/'references.json').write_text(json.dumps(verified,ensure_ascii=False,indent=1)+'\n')
    print(len(verified),'books,',len(data),'entries,',sum(bool(v['quote']) for v in data.values()),'quotes')
if __name__=='__main__':audit()
