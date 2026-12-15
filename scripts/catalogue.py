"""Public bibliography, grouped in reading order."""
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
GROUPS = [
    ('labyrinths', 'Лабиринты Ехо', range(1,9)),
    ('chronicles', 'Хроники Ехо', range(12,20)),
    ('dreams', 'Сновидения Ехо', range(21,29)),
    ('curtain', 'Тяжёлый свет Куртейна',range(37,43)),
    ('chimeras','Гнёзда Химер',[10,11]),
    ('myths','Энциклопедия мифов',[62,63]),
    ('novels','Романы и другие книги',[9,20,43,67,78,107,29,82]),
    ('stories','Сборники рассказов',[83,77,76,72,74,65,66,69,85,87,88,89]),
    ('notes','Заметки и эссе',[64,71,81,101,86,102,103,104,105]),
    ('tales','Русские инородные сказки',range(109,117)),
    ('anthologies','Антологии',[*range(44,62),68,73,75,79,80,84]),
    ('authors','Лабиринты Макса Фрая',[90,91,*range(93,101)]),
]
DUPLICATES={20:70,65:122,67:106,72:120,74:121,76:119,77:118,78:108,83:117,91:92}
CATS={'B':('books','Книги','Книга'), 'P':('people','Персонажи','Персонаж'), 'L':('places','Локации','Локация'), 'I':('items','Предметы','Предмет'), 'O':('groups','Организации','Организация')}
def records():
    data={}
    for path in sorted((ROOT/'research').glob('*.txt')):
        for num,line in enumerate(path.read_text().splitlines(),1):
            if not line.strip() or line.startswith('#'): continue
            row=[c.strip() for c in line.split('|')]
            kind,key=row[:2]
            if kind=='B':
                assert len(row)==6,(path,num,row)
                text,p,quote,links=row[2:]
                title=alias=''
                ref=key+':'+p
                key='b'+key
            else:
                assert len(row)==8,(path,num,row)
                title,alias,text,ref,quote,links=row[2:]
            assert key not in data and re.fullmatch('[a-z0-9-]+',key) and kind in CATS, (path,num,key)
            refs=[tuple(map(int,r.strip().split(':'))) for r in ref.split(',') if r.strip()]
            assert refs and all(len(r)==2 for r in refs), (key,ref)
            data[key]=dict(kind=kind,title=title,text=text,quote=quote,alias=[a.strip() for a in alias.split(',') if a.strip()],ref=refs,links=[a.strip() for a in links.split(',') if a.strip()])
    return data

def episodes(data):
    for line in (ROOT/'research'/'episodes.tsv').read_text().splitlines():
        k,heading,raw,links,text=line.split('|')
        refs=[tuple(map(int,x.split(':'))) for x in raw.split(',')]
        data[k].setdefault('episodes',[]).append((heading,refs,text))
        data[k]['ref'].extend(p for p in refs if p not in data[k]['ref'])
        data[k]['links'].extend(l for l in links.split(',') if l not in data[k]['links'])
    return data
