"""Optional local audit of the bibliography. No book text is written to the site."""
import re, json, collections
from catalogue import ROOT, GROUPS, records, episodes, eligible
from lxml import etree

def read_fb2(path,with_notes=False,book=None):
    parser=etree.XMLParser(recover=True,resolve_entities=False,no_network=True,huge_tree=True)
    root=etree.fromstring(path.read_bytes(),parser)
    for node in root.iter():
        if isinstance(node.tag,str): node.tag=node.tag.split('}')[-1]
    result=[]
    for node in root.find('body').iter('p','subtitle','v','text-author'):
        s=' '.join(''.join(node.itertext()).replace('\xad','').split())
        if s: result.append(('# ' if node.getparent().tag=='title' or node.tag=='subtitle' else '')+s)
    if book is not None:
        result=[line if eligible(book,p) else '' for p,line in enumerate(result,1)]
    if not with_notes:return result
    # Preserve the edition's printed note numbers separately from main-body paragraphs.
    notes={}
    for i,sec in enumerate(root.findall('body[@name="notes"]/section'),1):
        title=sec.find('title')
        if title is not None:assert ''.join(title.itertext()).strip()==str(i),(path,i)
        raw=' '.join(''.join(x.itertext()) for x in sec if x!=title)
        if book is not None and not eligible(book,-i):continue
        notes[-i]=' '.join(raw.replace('\xad','').split())
    return result,notes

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
'e-timebridge':r'Мост\w* Времени','e-cats':r'[Аа]рмстронг и Элла»','e-gazhin':'Гажин','e-armstrong':r'Армстронг(?:а|ом|у)?(?!\w| и Элл[а-я]+»)', 'e-ella':r'Элл(?:а|ы|е|у|ой)\b(?!»)', 'e-furry':r'Мохнат\w* [Дд]ом\w*',
'e-aisa':r'Шимор\w+ Тек|Айс[аеыу]\b(?!»)','e-maba':'Маба Калох','e-kekki':'Кекки','e-ariama':'Варих[аеуы] Ариам','e-illayuni':'Иллайуни','e-digoran':'Дигоран Ари Турбон','e-eshi':'Эши Харабагуд',
'e-aisa-ship':r'Айс[аеыу]»','e-achuani':r'Атв(?:[аыеу]|ой) Ачуани',
'e-atva':r'Атв(?:[аыеу]|ой) Курайс','e-getti':r'Гетти Ейхелли','e-mahoni':r'Махони Анмахони',
'm-true':r'Истинн\w+ [Мм]аги','m-obvious':r'Очевидн\w+ [Мм]аги','m-speech':r'Безмолвн\w+ реч','m-heart':r'Сердц[аеу] Мира','m-gap':r'Щел\w+ между Мирами', 'm-shadow':r'Т[её]мн\w+ [Пп]ут[ьеёияюм]', 'm-grades':r'ступен\w* Очевидной магии','e-menin':'М[её]нин',
'e-butterfly':r'Орден\w* Спящей Бабочки','e-code':r'Кодекс\w* Хрембер',
'v-curtain':'Тони Куртейн','v-stefan':'Стефан','v-nehisi':'Нёхиси','v-eva':'Эв[ауеыой]',
'v-kara':r'Кар[аеуы]\b','v-hanna':'Ханна-Лор','v-edo':r'Эдо\b','v-other':r'Друг(?:ой|ую|ая) Сторон',
'v-lucy':r'Люси\b','v-edgar':'Блетти Блис|Эдгар','v-ena':r'Эн[аеуы]\b',
'v-jeanne':'Жанн','v-kvitni':'Квитни','v-cyrus':'Сайрус','v-ellival':'Элливал',
'v-beacon':'Маяк','v-uzupis':'Ужупис','v-sabina':'Сабин','v-border':r'Граничн\w+ (?:полици|отдел)',
'v-vilnius':'Вильнюс','v-hans':r'Ганс[аеуо]?\b','v-algis':'Альгис',
'v-jurgis':'Юргис','v-porog':r'жрец\w* Порога|культ\w* Порога',
}
names.update({
'e-kiba':r'Киб(?:[аеыу]|ой) Аццах','e-kimar':r'Киб(?:[аеыу]|ой) Кимар',
'e-nanka':r'Нанк(?:[аеуи]|ой) [ЕЁ]к\b','e-virayda':r'Нанк(?:[аеуи]|ой) Вирайд',
'e-artist':r'Анн(?:[ауые]|ой)\b','e-ish':r'Иш\b',
'e-manga':r'Манг(?:[аеуи]|ой) Мелифаро|с[еэ]р\w* Манг[аеиу]\b',
'e-bahba':r'Бахб(?:[аеыу]|ой)\b','e-filo':'«Фило»','e-encyclopedia':r'Энциклопеди\w+ Мира',
'e-henna':r'Хенн[аеыу]\b','e-hmiro':'Хмиро','e-buurahri':'Буурахри','e-summoni':r'Суммони\b',
'e-gravvi':r'Гравви\b','e-hat':r'шляп\w+ короля М[её]нина','e-sword':r'[мМ]еч\w* [кК]ороля М[её]нина',
'e-kingshadow':r'Тен\w+ (?:[кК]ороля )?М[её]нина','m-menin-dream':r'С(?:он|н[ауюе]|ном) М[её]нина',
'm-guard':r'Страж\w* [Пп]орога','m-lonely':r'Одинок\w+ Тен','m-maker':r'Вершител\w+',
'm-scent':r'нюхач\w*\b','e-pain':r'Источник\w* Боли','e-dorot':r'Дорот(?:[аеу]|ом)?\b',
'e-quiet':r'Тих\w+ Город','e-manuhi':r'[Мм]анух\w*\b','g-cherhavla':r'Черхавл',
'e-asylum':r'Приют\w* Безумных','e-ande':'Андэ Пу',
'e-alliroh':r'Алотхо\b','e-magawa':r'Магахонск\w+ лес','e-henha':r'Хенха\b',
'e-anmokari':r'Анмокари','e-rulh':r'Рулх\b','e-royalbridge':r'Королевск\w+ [Мм]ост',
'e-greenmoons':r'Орден\w* Зел[её]ных Лун','e-heilah':r'Хейлах\b','e-helvi':r'Хелви\b',
'e-kairena':r'Кайрен\w+ Умат','e-kenleh':r'Кенлех\b','e-gugimagon':'Гугимагон',
'e-shihola':r'Шихол[аеыуо]','e-droopy':'Друппи','e-drima':'Дримарондо',
'e-nen':'Неннурех','e-zehha':'Моддорок','e-mener':'Менер Гюсот','e-foxes':r'Магахонск\w+ Лис',
'e-mantle':r'Манти\w+ Смерти','m-sphere':r'Смертн\w+ [Шш]ар','m-name':r'Истинн\w+ [Ии]м[яе]',
'm-exchange':r'Обмен\w* Ульвиара','m-step':r'Шаг\w* Муммар','m-scourge':r'Бич\w* [Мм]агов',
'e-band':r'повязк\w+ Великого Магистра','e-fairiba':'Файриб','e-barha':'Барха Бачой',
})
def nearest_titles(n, lines):
    headings={}
    last=''
    for i,line in enumerate(lines,1):
        if line.startswith('# ') and re.search(r'[A-Za-zА-Яа-яЁё0-9]',line):
            s=re.sub(r'\[\d+\]','',line[2:]).strip()
            if len(s)<115 and not re.search(r'из сборника|^Макс(?:им)? Фрай$|^Фрай Максим$|^Составитель',s,re.I):
                last=s.capitalize() if s.isupper() else s
        if n in [41,42] and line.startswith('# ') and re.search(r'\d{4} года',line):last=headings.get(i-1,'')+' · '+line[2:]
        headings[i]=last if i>2 else ''
    return headings

def audit():
    files=sorted((ROOT/'Книги и краткие содержания').rglob('*.fb2'))
    assert len(files)==122, 'Нужен исходный набор FB2'
    data=episodes(records())
    selected={n for _,_,nums in GROUPS for n in nums}
    by_book=collections.defaultdict(list)
    for k,row in data.items():
        for _,refs,_,quote in [('',row['lead'],'',row['quote']),*row.get('episodes',[])]:
            for i,(n,p) in enumerate(refs):
                assert n in selected and eligible(n,p),(k,n,p)
                by_book[n].append((p,k,quote if not i else ''))
    verified={}
    for n in sorted(selected):
        path=files[n-1]
        lines,notes=read_fb2(path,with_notes=True,book=n)
        labels=nearest_titles(n,lines)
        labels.update({p:'Примечания' for p in notes})
        refs={}
        for p,k,q in by_book[n]:
            assert 0<p<=len(lines) or p in notes,(k,n,p,len(lines))
            passage=notes[p] if p<0 else lines[p-1]
            assert q in passage, (k,n,p,q)
            assert len(q.split())<=15,(k,q)
            refs[str(p)]=labels[p]
        found={}
        if n in [*range(1,9),*range(12,20),*range(21,29),*range(37,43)]:
            # Secondary index. Only the paragraph number of the first matching passage is stored.
            text='\n'.join('' if line.startswith('# ') else line for line in lines)
            for k,pattern in names.items():
                if k not in data or (k.startswith('v')!=(n>=37)):continue
                if k=='e-artist' and n!=21:continue
                if k=='e-ish' and n not in (23,27):continue
                regex=re.compile(r'\b(?:'+pattern+')')
                match=regex.search(text)
                if match is None:continue
                end=text.find('\n',match.end())
                if end>=0 and regex.search(text,end):
                    p=text.count('\n',0,match.start())+1
                    found[k]=p
                    refs[str(p)]=labels[p]
        verified[n]=[refs,found]
    (ROOT/'research'/'references.json').write_text(json.dumps(verified,ensure_ascii=False,indent=1)+'\n')
    print(len(verified),'books,',len(data),'entries,',sum(bool(q) for rows in by_book.values() for _,_,q in rows),'quotes')
if __name__=='__main__':audit()
