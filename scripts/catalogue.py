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
    ('novels','Романы и другие книги',[9,20,43,67,107]),
    ('stories','Сборники рассказов',[83,77,76,72,74,65,66,69,85,87,88,89]),
    ('notes','Заметки и эссе',[64,71,81,101,86,102,103,104,105]),
]
DUPLICATES={20:70,65:122,67:106,72:120,74:121,76:119,77:118,83:117}
CATS={'B':('books','Книги','Книга'), 'P':('people','Персонажи','Персонаж'), 'L':('places','Локации','Локация'), 'M':('magic','Магия','Магия'), 'I':('items','Предметы','Предмет'), 'O':('groups','Организации','Организация')}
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
            data[key]=dict(kind=kind,title=title,text=text,quote=quote,alias=[a.strip() for a in alias.split(',') if a.strip()],ref=refs,lead=refs.copy(),links=[a.strip() for a in links.split(',') if a.strip()])
    return data

def episodes(data):
    source_dir=ROOT/'research'
    paths=[*sorted((source_dir/'sections').glob('*.tsv')),source_dir/'episodes.tsv']
    for path in paths:
        for i,line in enumerate(path.read_text().splitlines(),1):
            if not line.strip() or line.startswith('#'):continue
            fields=[x.strip() for x in line.split('|')]
            assert len(fields) in (5,6),(path,i,fields)
            k,heading,raw,links,text=fields[:5]
            quote=fields[5] if len(fields)>5 else ''
            assert k in data and heading and text and raw,(path,i,k)
            refs=[tuple(map(int,x.split(':'))) for x in raw.split(',')]
            assert all(len(ref)==2 and ref[0]>0 and ref[1]!=0 for ref in refs),(path,i,k)
            row=data[k]
            row.setdefault('episodes',[]).append((heading,refs,text,quote))
            row['ref'].extend(p for p in refs if p not in row['ref'])
            row['links'].extend(l.strip() for l in links.split(',') if l.strip() and l.strip() not in row['links'])
    return data

# These author collections reprint stories from the omitted cycle. The boundaries
# follow the headings in these particular editions, including the intervening short lines.
EXCLUDED_SECTIONS={
    66:[(119,332),(917,1101),(1128,1308)],
    69:[(7,566),(964,1131),(1509,2325),(3121,3138)],
    74:[(379,428),(1065,1127),(1181,1237)],
    76:[(13,227),(271,344),(505,558),(664,683),(960,1016)],
    87:[(36,75),(105,241),(336,480),(558,672),(850,1214),(1277,1405),(1450,1546),(1568,1788)]
}
EXCLUDED_NOTES={66:{8},69:{1,2,3,4,5,6,21,22,23,24,25,26,27,30},74:{7,18,19,23,24},76:{1},87:{3,4,11,12,13}}
def eligible(n,p):
    if p<0:return -p not in EXCLUDED_NOTES.get(n,set())
    return not any(first<=p<=last for first,last in EXCLUDED_SECTIONS.get(n,[]))
