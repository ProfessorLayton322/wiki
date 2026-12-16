# Фрайвики · Миры Макса Фрая

**[Открыть текстовую энциклопедию на GitHub Pages](https://professorlayton322.github.io/wiki/)**

Вики по книгам Макса Фрая. В статьях есть сюжетные подробности, в том числе развязки.

| Раздел | Статей |
| --- | ---: |
| [Книги](https://professorlayton322.github.io/wiki/books.html) | 60 |
| [Персонажи](https://professorlayton322.github.io/wiki/people.html) | 322 |
| [Локации](https://professorlayton322.github.io/wiki/places.html) | 226 |
| [Магия](https://professorlayton322.github.io/wiki/magic.html) | 98 |
| [Предметы](https://professorlayton322.github.io/wiki/items.html) | 96 |
| [Организации](https://professorlayton322.github.io/wiki/groups.html) | 49 |
| [Все статьи](https://professorlayton322.github.io/wiki/all.html) | **851** |

## С чего начать

- В [биографии сэра Макса](https://professorlayton322.github.io/wiki/e-max.html) можно проследить его знакомство с Ехо, работу в Тайном Сыске, разлуку с друзьями и возвращение.
- В [путеводителе](https://professorlayton322.github.io/wiki/atlas.html) можно пройтись по [улицам Ехо](https://professorlayton322.github.io/wiki/atlas.html#streets), выбрать [трактир у реки](https://professorlayton322.github.io/wiki/atlas.html#echo-food), заглянуть в [Кеттари](https://professorlayton322.github.io/wiki/e-kettari.html) или проследить [маршрут поезда Агаты](https://professorlayton322.github.io/wiki/atlas.html#train).
- В разделе о магии сопоставлены [Истинная](https://professorlayton322.github.io/wiki/m-true.html) и [Очевидная](https://professorlayton322.github.io/wiki/m-obvious.html) магия. Отдельные статьи посвящены [Тёмному Пути](https://professorlayton322.github.io/wiki/m-shadow.html), [искусству сновидений](https://professorlayton322.github.io/wiki/m-dream.html) и [Кодексу Хрембера](https://professorlayton322.github.io/wiki/e-code.html).

В разделе [«В других статьях»](https://professorlayton322.github.io/wiki/e-max.html#elsewhere) название ведёт в начало статьи, а подпись рядом с ним — прямо к нужному эпизоду. В больших списках есть поиск по названию статьи или раздела.

## Источники и состав

В основу статей легли тексты книг и авторские примечания. Короткие цитаты сверены с изданиями. Ссылки с номерами абзацев ведут к указателю на странице соответствующей книги. В длинных указателях есть поиск по имени, главе и номеру абзаца. Из указателя можно вернуться к конкретному фрагменту статьи. [Как найти источник](https://professorlayton322.github.io/wiki/about.html#sources).

В библиографию включены произведения, у которых единственным автором указан Макс Фрай. Коллективные антологии и книги в соавторстве исключены. Повторные экземпляры одной книги объединены. Различия в составе двух изданий «Сказок и историй» отмечены на странице книги. Обе версии «Гнёзд Химер» и два варианта финала «Тяжёлого света Куртейна» имеют самостоятельные страницы.

Разобраны избранные сюжеты и действующие лица. В трёх циклах Ехо и «Тяжёлом свете Куртейна» есть также автоматический указатель упоминаний. Он может находить совпадения имён. Исходные книги, справочный PDF и документ с пересказами в репозиторий не входят.

## Сборка

GitHub Pages публикует папку `docs/` из ветки `main`. Для просмотра можно открыть `docs/index.html`. Поиск и закладки работают в браузере.

Для пересборки из корня репозитория нужен Python 3.10 или новее.

```sh
python3 scripts/build.py
python3 scripts/check.py
```

В `research/` хранятся тексты статей, библиография, номера абзацев и названия разделов. Скрипт `scripts/sources.py` нужен только для сверки с локальными оригиналами и обновления указателя. Он использует библиотеку `lxml` и исходную структуру каталогов FB2.

Шрифты Cormorant Garamond, Lora и Golos Text поставляются вместе с лицензиями в `docs/assets/fonts/`.
