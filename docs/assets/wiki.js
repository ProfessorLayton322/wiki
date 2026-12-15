'use strict';
(() => {
  const page = document.body.dataset.page;
  const $ = id => document.getElementById(id);
  const input = $('q'), hints = $('matches'), index = window.entries;
  const ru = s => s.toLowerCase().replaceAll('ё', 'е').replace(/[^a-zа-я0-9]+/g,' ').trim();
  const latinLookalikes = {'a':'а','c':'с','e':'е','k':'к','m':'м','o':'о','p':'р','t':'т','x':'х','y':'у'};
  const variants = s => ru(s).replace(/[acekmoptxy]/g, l=>latinLookalikes[l]);
  const normalized = index.map(row => row.map(variants));
  const categories = {B:'Книги',P:'Персонажи',L:'Локации',M:'Магия',I:'Предметы',O:'Организации'};
  let fullText, selectedKind='';
  const passages=new Map();
  function loadText(){
    if(fullText)return fullText;
    fullText=new Promise(resolve=>{
      const script=document.createElement('script');
      script.onload=()=>{
        for(let i=0;i<index.length;i++){
          const id=index[i][0];
          const fragments=(window.articleBodies[id]||[]).map(([anchor,original])=>[anchor,original,variants(original)]);
          passages.set(id,fragments);
          normalized[i][4]=fragments.map(x=>x[2]).join(' ');
        }
        delete window.articleBodies;
        resolve(true);
      };
      script.onerror=()=>resolve(false);
      script.src='assets/index.js';
      document.head.append(script);
    });
    return fullText;
  }
  function showPassage(){
    if(!location.hash)return;
    const target=$(location.hash.slice(1));
    if(!target)return;
    const chapter=target.closest('details');
    if(chapter)chapter.open=true;
    if(chapter || target.classList.contains('chunk')){
      requestAnimationFrame(()=>target.scrollIntoView({block:'start'}));
    }
  }
  window.addEventListener('hashchange',showPassage);
  window.addEventListener('pageshow',showPassage);
  showPassage();
  const storeName = 'freiwiki.saved.v1';
  function bookmarks() {
    try {
      const keys = JSON.parse(localStorage.getItem(storeName) || '[]');
      return Array.isArray(keys) ? keys.filter(k=>index.some(row=>row[0]===k)) : [];
    } catch {return []}
  }
  // Compare longer Russian words in different grammatical cases. Exact results come first.
  function rootWord(word) {
    const short=word.replace(/(иями|ями|ыми|ими|его|ого|ому|ему|ами|ая|яя|ой|ей|ом|ем|ые|ие|ых|их|ую|юю|ию|ах|ам|ов|ев|ою|ею|и|ы|а|я|е|у|ю|ь)$/,'');
    return short.length>=4 ? short : word;
  }
  const terms=s=>variants(s).split(' ').filter(Boolean).map(rootWord);
  function search(s) {
    const query = variants(s);
    if (!query) return [];
    const words = query.split(' ').filter(Boolean);
    const stems=words.map(rootWord);
    return normalized.map(([key,title,desc,aliases,text], i) => {
      const full = title+' '+aliases+' '+desc+' '+text;
      if (!stems.every(word=>full.includes(word))) return null;
      const score = title===query ? 0 : title.startsWith(query) ? 1 :
        (' '+title+' ').includes(' '+query+' ') ? 2 : aliases.includes(query) ? 3 :
        words.every(w=>title.includes(w)) ? 4 : stems.every(w=>title.includes(w)) ? 5 : desc.includes(query) ? 6 :
        text.includes(query) ? 7 : words.every(w=>full.includes(w)) ? 8 : 9;
      return [score, index[i]];
    }).filter(Boolean).sort((a,b)=>a[0]-b[0]||a[1][1].localeCompare(b[1][1],'ru')).map(pair=>pair[1]);
  }
  function row([key,title,desc,aliases],compact=false,query="") {
    const link=document.createElement('a'), small=document.createElement('span');
    link.href=key+'.html';
    link.textContent=title;
    small.textContent=desc;
    if(compact){ link.append(small); return link; }
    const li=document.createElement('li');
    li.append(link,small);
    if(query && passages.has(key)){
      const stems=terms(query);
      if(!stems.every(w=>variants(title+' '+aliases).includes(w))){
        const match=passages.get(key).find(([,raw,normal])=>stems.every(w=>normal.includes(w)));
        if(match){
          const [anchor,original]=match;
          const snippet=document.createElement('p');
          const start=Math.max(0,original.toLowerCase().replaceAll('ё','е').indexOf(stems[0])-45);
          const cut=start ? original.indexOf(' ',start)+1 : 0;
          const last=original.lastIndexOf(' ',cut+165);
          const end=original.length>cut+173&&last>cut ? last:original.length;
          snippet.textContent=(cut?'…':'')+original.slice(cut,end).trim()+(end<original.length?'…':'');
          li.append(snippet);
          if(anchor!=='intro')link.hash=anchor;
        }
      }
    }
    return li;
  }
  async function results() {
    if(page!=='saved' && page!=='search')return;
    const saved=page==='saved';
    const query=new URLSearchParams(location.search).get('q')||'';
    const complete=saved || !query || await loadText();
    const rows=saved ? bookmarks().map(key=>index.find(item=>item[0]===key)) : search(query);
    const filters=$('filters');
    filters.replaceChildren();
    const kinds=Object.keys(categories).filter(k=>rows.some(r=>r[5]===k));
    if(!kinds.includes(selectedKind))selectedKind='';
    if(kinds.length>1){
      for(const kind of ['',...kinds]){
        const button=document.createElement('button');
        const number=kind?rows.filter(r=>r[5]===kind).length:rows.length;
        button.textContent=(categories[kind]||'Все')+' · '+number;
        button.setAttribute('aria-pressed',String(kind===selectedKind));
        button.dataset.kind=kind;
        button.addEventListener('click',()=>{
          selectedKind=kind;
          results().then(()=>filters.querySelector('[data-kind="'+kind+'"]')?.focus());
        });
        filters.append(button);
      }
    }
    const shown=rows.filter(r=>!selectedKind||r[5]===selectedKind);
    $('results').replaceChildren(...shown.map(item=>row(item,false,saved?"":query)));
    const note=$('status');
    if(saved) {
      note.textContent=rows.length ? 'Сохранено в этом браузере — '+rows.length : 'Пока нет закладок. Нажмите «В закладки» на странице книги или статьи.';
    }else{
      if(document.activeElement!==input)input.value=query;
      note.textContent=!query ? 'Введите запрос в строку поиска.' : rows.length ? 'По запросу «'+query+'» найдено — '+rows.length : 'По запросу «'+query+'» ничего не найдено. Попробуйте часть названия или другое имя.';
      if(!complete)note.textContent+=' Тексты статей не загрузились. Поиск выполнен по названиям и именам.';
    }
  }
  let current=-1;
  function close(){hints.hidden=true;input.setAttribute('aria-expanded','false'); current=-1;input.removeAttribute('aria-activedescendant')}
  function suggest(){
    input.removeAttribute('aria-activedescendant');
    current=-1;
    const q=input.value.trim();
    if(!q){close();return}
    const rows=search(q);
    const links=rows.slice(0,6).map(item=>row(item,true));
    const last=document.createElement('a');
    last.className='total';
    last.textContent=rows.length?'Все результаты ('+rows.length+')':'Совпадений нет. Открыть указатель';
    last.href=rows.length?'search.html?q='+encodeURIComponent(q):'all.html';
    hints.replaceChildren(...links,last);
    [...hints.children].forEach((el,i)=>{el.id='hint'+i;el.setAttribute('role','option');el.setAttribute('aria-selected','false')});
    input.setAttribute('aria-expanded','true');
    hints.hidden=false;
  }
  input.addEventListener('input',()=>{suggest();loadText()});
  input.addEventListener('focus',()=>{
    if(page!=='search')suggest();
    loadText().then(()=>{
      if(document.activeElement===input&&!hints.hidden&&current<0)suggest();
    });
  });
  input.form.addEventListener('submit',e=>{
    if(current>=0&&!hints.hidden){e.preventDefault();hints.children[current].click();}
    else if(!input.value.trim()){e.preventDefault();input.focus()}
  });
  input.addEventListener('keydown',e=>{
    if(e.key==='Escape'){e.preventDefault();close();input.blur();return;}
    if(!['ArrowDown','ArrowUp'].includes(e.key))return;
    e.preventDefault();
    if(hints.hidden)suggest();
    if(hints.hidden)return;
    const size=hints.children.length;
    current=current<0?(e.key==='ArrowDown'?0:size-1):(current+(e.key==='ArrowDown'?1:-1)+size)%size;
    [...hints.children].forEach((el,i)=>{el.classList.toggle('highlight',i===current);el.setAttribute('aria-selected',String(i===current))});
    hints.children[current].scrollIntoView({block:'nearest'});
    input.setAttribute('aria-activedescendant','hint'+current);
  });
  document.addEventListener('keydown',e=>{
    if(e.key==='/'&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&document.activeElement!==input){
      e.preventDefault();input.focus();input.select();
    }
    if(e.key==='Escape')close();
  });
  document.addEventListener('click',e=>{if(!input.form.contains(e.target))close()});
  input.form.addEventListener('focusout',e=>{if(e.relatedTarget&&!input.form.contains(e.relatedTarget))close()});
  $('random').addEventListener('click',()=>{
    let key=page;
    while(key===page)key=index[Math.floor(Math.random()*index.length)][0];
    location.href=key+'.html';
  });
  function sync(){
    if($('save')){
      const saved=bookmarks().includes(page);
      $('save').setAttribute('aria-pressed',String(saved));
      $('save').querySelector('span').textContent=saved?'В закладках':'В закладки';
    }
    document.querySelector('.saved').classList.toggle('has',!!bookmarks().length);
    results();
  }
  $('save')?.addEventListener('click',()=>{
    const keys=bookmarks();
    const next=keys.includes(page)?keys.filter(k=>k!==page):[page,...keys];
    try{localStorage.setItem(storeName,JSON.stringify(next));sync()}
    catch{$('feedback').textContent='Браузер запретил сохранение закладок.'}
  });
  $('copy')?.addEventListener('click',async()=>{
    try{
      await navigator.clipboard.writeText(location.href);
      $('feedback').textContent='Ссылка скопирована';
      setTimeout(()=>$('feedback').textContent='',2500);
    }catch{window.prompt('Скопируйте ссылку',location.href)}
  });
  sync();
  window.addEventListener('pageshow',sync);
  window.addEventListener('storage',sync);
})();
