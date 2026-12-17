
(function(){
  var $ = function(s){ return document.querySelector(s); };
  document.addEventListener('keydown', function(e){
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest('input,textarea,dialog')) {
      e.preventDefault();
      if (document.body.classList.contains('focused')) $('#focus').click();
      q.focus();
    }
  });
  // 窄屏导航常驻顶栏第二排，不再折叠，这里无需脚本开合
  // 顶栏检索 → 跳检索页（data-root 带出相对层级，深度 1 的页面才不会指到 works/search.html）
  var q = document.getElementById('q');
  if (q) {
    q.addEventListener('keydown', function(e){
      if (!e.isComposing && e.key === 'Enter' && q.value.trim()) {
        var root = q.getAttribute('data-root') || '';
        location.href = root + 'search.html?q=' + encodeURIComponent(q.value.trim());
      }
    });
  }
  document.querySelectorAll('.ticks button').forEach(button=>{
    button.onclick = ()=>{
      for (const item of button.parentElement.children) {
        item.setAttribute('aria-pressed',item===button);
        document.getElementById(item.getAttribute('aria-controls')).hidden = item!==button;
      }
    };
  });
  // 今日一篇（带一句话入坑看点 + 换一篇）
  var today = document.getElementById('today');
  if (today && window.__TODAY__) {
    var ws = window.__TODAY__;
    // Avoid repeating the four introductory works on first load only.
    const featured = new Set(Array.from(document.querySelectorAll('.pick'), a => a.getAttribute('href')));
    const others = ws.filter(w => !featured.has(w.u));
    const pool = others.length ? others : ws;
    var curIdx = ws.indexOf(pool[Math.floor(Math.random() * pool.length)]);
    function paintToday(i){
      var w = ws[i];
      today.innerHTML = '<a class="t" href="' + w.u + '">' + w.t + '</a>' +
        '<div class="m">' + w.d + ' · ' + w.c.toLocaleString() + ' 字 · 约 ' + w.r + '</div>' +
        '<p>' + w.h + '</p><a class="begin" href="' + w.u + '">开始阅读　→</a>';
    }
    paintToday(curIdx);
    var shuf = document.getElementById('today-shuffle');
    if (shuf) shuf.addEventListener('click', function(){
      curIdx = (curIdx + 1 + Math.floor(Math.random() * (ws.length - 1))) % ws.length;
      paintToday(curIdx);
    });
  }
  // 检索
  var sq = document.getElementById('sq');
  if (sq && window.__INDEX__) {
    var idx = window.__INDEX__, out = $('#results'), hint = $('#hint');
    let scope = '全部', limit = 40;
    const more = document.createElement('button');
    more.id = 'more-results';
    more.hidden = true;
    more.textContent = '查看更多';
    out.after(more);
    more.onclick = () => {limit += 40; run(sq.value.trim());};
    $('#scope').onclick = e => {
      if (!e.target.matches('button')) return;
      scope = e.target.textContent;
      for (const b of $('#scope').children) b.setAttribute('aria-pressed', b===e.target);
      limit = 40;
      run(sq.value.trim());
    };
    var pre = new URLSearchParams(location.search).get('q');
    if (pre) { sq.value = pre; run(pre); }
    var timer = null;
    sq.addEventListener('input', function(){
      clearTimeout(timer);
      timer = setTimeout(function(){ limit = 40; run(sq.value.trim()); }, 120);
    });
    function esc(s){ var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
    function run(kw) {
      more.hidden = true;
      if (!kw) { out.innerHTML = ''; hint.textContent = '点击结果打开对应篇目、段落或原版注释。'; return; }
      var hits = [];
      for (var i = 0; i < idx.length; i++) {
        var it = idx[i];
        if (scope!=='全部' && !it.p.startsWith(scope)) continue;
        var at = it.t.indexOf(kw);
        if (at >= 0) {
          var s = Math.max(0, at - 30), e = Math.min(it.t.length, at + kw.length + 40);
          var snip = (s>0?'……':'') + it.t.slice(s, e) + (e<it.t.length?'……':'');
          hits.push({w: it.w, p: it.p, u: it.u, snip: snip});
        }
      }
      hits.sort((a,b)=>Number(b.p==='篇名')-Number(a.p==='篇名'));
      hint.textContent = '命中 ' + hits.length + ' 条';
      more.hidden = hits.length <= limit;
      out.innerHTML = hits.slice(0,limit).map(function(h){
        var snip = esc(h.snip);
        var mk = esc(kw);
        var at = h.snip.indexOf(kw);
        if (at >= 0) snip = esc(h.snip.slice(0, at)) + '<em>' + mk + '</em>' + esc(h.snip.slice(at + kw.length));
        return '<a class="result" href="' + h.u + '"><div class="rw">' + esc(h.w) + ' · ' + h.p + '</div><div class="rt">' + snip + '</div></a>';
      }).join('') || '<div class="result-empty">没有命中。换个词试试——或去<a href="concepts.html" style="color:var(--teal)">概念图谱</a>按主题浏览。</div>';
    }
  }
  // 矛盾论工具
  if (window.__TOOL__) {
    var scenes = window.__TOOL__, tabs = document.getElementById('tabs'), stage = document.getElementById('scene'), ex = document.getElementById('explain');
    function esc(s){ var d = document.createElement('div'); d.textContent = (s == null ? '' : s); return d.innerHTML; }
    // 阶段文案里要挂脚注时，scene.fn 给注号，跳页末「注 1 / 注 2」
    function fnRef(s) {
      if (!s.fn) return '';
      var n = esc(s.fn);
      return ' <a class="fn-ref" href="#fn' + n + '" title="见注 ' + n + '">注 ' + n + '</a>';
    }
    function render(i) {
      var s = scenes[i];
      // 按 group 分块：每块＝组名 + 该组按钮。之前把组名与按钮平铺在同一层，
      // flex 折行时组名会和上一组按钮混排（「《矛盾论》原例」飘到中国阶段按钮右边）
      var groups = [], idx = {}, tb = [];
      scenes.forEach(function(x, j){
        if (!(x.group in idx)) { idx[x.group] = groups.length; groups.push({ name: x.group, items: [] }); }
        groups[idx[x.group]].items.push({ scene: x, i: j });
      });
      tb = groups.map(function(g){
        return '<span class="tool-tab-group"><span class="tool-tab-grp">' + esc(g.name) + '</span>'
          + g.items.map(function(o){
              return '<button type="button" data-i="' + o.i + '" class="tool-tab' + (o.i === i ? ' on' : '') + '">' + esc(o.scene.name) + '</button>';
            }).join('') + '</span>';
      });
      tabs.innerHTML = tb.join('');
      Array.prototype.forEach.call(tabs.querySelectorAll('button'), function(b){
        b.addEventListener('click', function(){ render(+b.getAttribute('data-i')); tabs.querySelector('.on').focus({preventScroll:true}); });
      });
      var sideChips = s.sides.map(function(x){
        var m = s.aspectMain && x === s.aspectMain;
        return '<span class="md-chip' + (m ? ' md-chip-main' : '') + '">' + esc(x) + (m ? '<em>矛盾主要方面</em>' : '') + '</span>';
      }).join('<span class="md-vs">对</span>');
      // 原文举的例子单独成行，用原文的年份写法（「一八四○」），不换成通行纪年
      var egs = (s.egs && s.egs.length)
        ? '<div class="md-egs"><span class="lb">原文举的例子</span>' +
          s.egs.map(function(x){ return '<span class="eg">' + esc(x) + '</span>'; }).join('') + '</div>'
        : '';
      // 原文没逐条列次要矛盾的那几格，就空着并说明；不拿史学叙述来填空
      var secBox = s.secondary.length
        ? '<div class="md-sec">' + s.secondary.map(function(x){
            return '<div class="md-sec-card">' + esc(x) + '</div>';
          }).join('') + '</div>' +
          '<div class="md-sec-note">' + esc(s.secnote || '次要矛盾 · 被主要矛盾规定和影响，随阶段相互转化') + '</div>'
        : '<div class="md-sec md-sec-empty"><div class="md-sec-hd">次要矛盾 · 原文未逐条列出</div>' +
          '<div class="md-sec-tx">' + esc(s.secnote || '') + '</div></div>';
      stage.innerHTML =
        '<div class="md-phase">' + esc(s.phase) + '</div>' +
        '<div class="md-grid">' +
          '<div class="md-main">' +
            '<div class="md-tag">' + esc(s.tag || '主要矛盾 · 现阶段谁说话算数') + '</div>' +
            '<div class="md-title">' + esc(s.main) + '</div>' +
            '<div class="md-sides">矛盾双方　' + sideChips + '</div>' +
            egs +
          '</div>' +
          secBox +
        '</div>' +
        '<div class="tool-change"><b>变的是什么</b>' + esc(s.change) + fnRef(s) + '</div>';
      ex.innerHTML = '<b>读法</b>　' + esc(s.note);
      syncQuotes(s.key);
    }
    // 阶段 ↔ 原文依据联动：只显示当前这一格对应的原文依据，去掉满屏压暗卡片的视觉干扰
    function syncQuotes(key) {
      var box = document.getElementById('yuju');
      if (!box) return;
      var n = 0;
      Array.prototype.forEach.call(box.querySelectorAll('.yj-q'), function(q){
        var hit = (q.getAttribute('data-for') || '').split(',').indexOf(key) >= 0;
        q.hidden = !hit;
        q.classList.toggle('on', hit);
        if (hit) n++;
      });
      var cap = document.getElementById('yuju-cap');
      if (cap) cap.textContent = '已筛出对应原文 ' + n + ' 段，点段号回原文核对。';
    }
    var start = 0, hashKey = (location.hash || '').replace('#', '');
    if (hashKey) {
      scenes.forEach(function(x, j){ if (x.key === hashKey) start = j; });
    }
    render(start);
  }

  // 原版注释：点正文里的〔N〕就地展开那条注释，不跳页底。
  // 不用 href 的原因：注释区默认折叠，跳过去也可能是收着的；就地弹更好读。
  (function(){
    var pop = null, opener, openedAt;
    function close(){ if (pop) { pop.parentNode.removeChild(pop); pop = null; } }
    document.addEventListener('click', function(e){
      var a = e.target && e.target.closest ? e.target.closest('.nref a') : null;
      if (!a) { if (!pop || !pop.contains(e.target)) close(); return; }
      e.preventDefault();
      var src = document.getElementById(a.getAttribute('data-note') || '');
      if (!src) return;
      var tx = src.querySelector('.note-tx');
      if (!tx) return;
      close();
      var box = document.createElement('div');
      box.className = 'note-pop';
      box.tabIndex = -1;
      box.setAttribute('role','note');
      var head = document.createElement('b');
      head.textContent = '注释 ' + a.textContent;
      var bodyT = document.createElement('div');
      bodyT.textContent = tx.textContent;
      box.appendChild(head);
      box.appendChild(bodyT);
      document.body.appendChild(box);
      opener = a;
      openedAt = window.scrollY;
      pop = box;
      box.focus({preventScroll:true});

      var r = a.getBoundingClientRect();
      var w = Math.min(380, window.innerWidth - 32);
      box.style.width = w + 'px';
      // fixed 定位，全部用视口坐标；滚动即关闭，不必换算 scrollY
      var left = r.left - 16;
      if (left + w > window.innerWidth - 16) left = window.innerWidth - w - 16;
      box.style.left = Math.max(12, left) + 'px';
      box.style.maxHeight = Math.max(100, Math.min(window.innerHeight*.46, Math.max(r.top,window.innerHeight-r.bottom)-24))+'px';
      if (r.top > window.innerHeight/2) {
        box.style.top = 'auto';
        box.style.bottom = (window.innerHeight - r.top + 8) + 'px';
      } else {
        box.style.top = (r.bottom + 8) + 'px';
      }
    });
    document.addEventListener('keydown', function(e){ if (pop && e.key === 'Escape') { close(); opener.focus({preventScroll:true}); } });
    window.addEventListener('scroll', ()=>{if(pop && Math.abs(window.scrollY-openedAt)>3) close();}, { passive: true });
  })();

  // 经典语录：本地收藏。只存 id，不存原文；localStorage 不可用时只在本次会话内有效。
  (function(){
    var list = document.getElementById('qtlist');
    if (!list) return;
    var KEY = 'maokb.fav.v1';
    var btns = [].slice.call(document.querySelectorAll('.fav'));
    var tabs = [].slice.call(document.querySelectorAll('.qv'));
    var countEl = document.getElementById('favn');
    var copyBtn = document.getElementById('qcopy');
    var emptyEl = document.getElementById('qtempty');
    var tab = 'all';

    var favs = (function(){
      try {
        var s = JSON.parse(localStorage.getItem(KEY) || '[]');
        return Array.isArray(s) ? s : [];
      } catch (e) { return []; }
    })();

    function save(){
      try { localStorage.setItem(KEY, JSON.stringify(favs)); } catch (e) {}
    }

    function paint(){
      btns.forEach(function(b){
        var on = favs.indexOf(b.getAttribute('data-id')) >= 0;
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        if (b.parentNode) b.parentNode.classList.toggle('on', on);
      });
      tabs.forEach(t=>t.setAttribute('aria-pressed',t.dataset.v===tab));
      if (countEl) countEl.textContent = favs.length;
      if (copyBtn) copyBtn.disabled = favs.length === 0;
      list.classList.toggle('only-fav', tab === 'fav');
      if (emptyEl) emptyEl.hidden = !(tab === 'fav' && favs.length === 0);
    }

    tabs.forEach(function(t){
      t.addEventListener('click', function(){
        tab = t.getAttribute('data-v');
        tabs.forEach(function(x){ x.classList.toggle('on', x === t); });
        paint();
      });
    });

    list.addEventListener('click', function(e){
      var b = e.target && e.target.closest ? e.target.closest('.fav') : null;
      if (!b) return;
      var id = b.getAttribute('data-id');
      var i = favs.indexOf(id);
      if (i >= 0) favs.splice(i, 1); else favs.push(id);
      save();
      paint();
    });

    // 收藏要能带走：拼成纯文本，附上可点的原文链接
    if (copyBtn) copyBtn.addEventListener('click', function(){
      var out = [];
      favs.forEach(function(id){
        var fig = list.querySelector('.qt[data-id="' + id + '"]');
        if (!fig) return;
        var t = fig.querySelector('.qt-t');
        var src = fig.querySelector('.qt-src');
        var a = src ? src.querySelector('a') : null;
        var meta = src ? src.textContent.replace(/↗/g, '').replace(/\s+/g, ' ').trim() : '';
        out.push('「' + (t ? t.textContent.trim() : '') + '」\n——' + meta + (a ? '\n' + a.href : ''));
      });
      var text = out.join('\n\n');
      function fallback(){
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.top = '-1000px';
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); done(); } catch (e) {}
        document.body.removeChild(ta);
      }
      function done(){
        var old = copyBtn.textContent;
        copyBtn.textContent = '已复制 ' + favs.length + ' 句';
        setTimeout(function(){ copyBtn.textContent = old; }, 1800);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, fallback);
      } else { fallback(); }
    });

    paint();
  })();

  document.querySelectorAll('.qt-t').forEach(function(el){
    el.addEventListener('keydown', function(e){
      if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); el.click(); $('#qcard-theme').focus({preventScroll:true}); }
    });
  });

  if($('#qtlist')){
    const back=$('#return-quote');
    $('#qtlist').addEventListener('click',()=>{
      back.hidden=!$('.qt.selected')?.offsetHeight;
    });
    back.onclick=()=>{
      const selected=$('.qt.selected .qt-t');
      if(selected){
        selected.scrollIntoView({block:'center'});
        selected.focus({preventScroll:true});
      }
    };
    document.querySelectorAll('.qv').forEach(btn=>btn.addEventListener('click',()=>{back.hidden=true}));
  }

  const dialog = $('#reader');
  if (dialog) {
    const list = $('#paragraphs'), panel = $('#layout'), article = $('.article');
    const paras = Array.from(article.children);
    const outline = $('.outline'), toggle = $('#outline-toggle'), links = $('.outline-list');
    const sections = Array.from(links.children, link=>({
      link, target:document.getElementById(link.hash.slice(1))
    }));
    let active;
    function revealActive(){
      if (!active || !links.clientHeight) return;
      const item = active.getBoundingClientRect(), box = links.getBoundingClientRect();
      if (item.top < box.top || item.bottom > box.bottom)
        links.scrollTop += item.top - box.top - (box.height - item.height)/2;
    }
    function trackSection(){
      // 取顶栏下方的阅读位置，连续的章、节标题也能分别定位。
      const line = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) + 12;
      let current = sections[0].link;
      for (const {link,target} of sections) {
        if (target.getBoundingClientRect().top > line) break;
        current = link;
      }
      if (scrollY + innerHeight >= document.documentElement.scrollHeight - 1)
        current = sections.at(-1).link;
      if (current === active) return;
      active?.removeAttribute('aria-current');
      active = current;
      active.setAttribute('aria-current','location');
      revealActive();
    }
    function setOutline(open){
      toggle.setAttribute('aria-expanded',String(open));
      if (open) revealActive();
    }
    toggle.onclick = ()=>setOutline(toggle.getAttribute('aria-expanded') !== 'true');
    outline.addEventListener('click',e=>{
      const link = e.target.closest('a');
      if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      if (link.hash === '#notes') notes.open = true;
      setOutline(false);
    });
    outline.addEventListener('keydown',e=>{
      if (e.key==='Escape' && toggle.getAttribute('aria-expanded')==='true'){
        setOutline(false);
        toggle.focus({preventScroll:true});
      }
    });
    function dismissOutline(e){
      if (!outline.contains(e.target)) setOutline(false);
    }
    document.addEventListener('pointerdown',dismissOutline);
    document.addEventListener('focusin',dismissOutline);
    new ResizeObserver(revealActive).observe(links);
    const state = {size:innerWidth<680?18:20,face:'serif',space:'2.05'};
    try {
      const saved = JSON.parse(localStorage.getItem('zxl.typesetting'));
      if (saved && Number.isInteger(saved.size) && saved.size>=16 && saved.size<=24
          && ['sans','serif'].includes(saved.face) && ['1.75','2.05'].includes(saved.space)) {
        Object.assign(state,saved);
      }
    } catch {}
    function paint(){
      article.style.fontSize = state.size+'px';
      article.style.setProperty('--leading',state.space);
      article.classList.toggle('serif',state.face==='serif');
      $('#size').textContent = state.size;
      $('#smaller').disabled = state.size<=16;
      $('#larger').disabled = state.size>=24;
      panel.querySelectorAll('[data-face],[data-space]').forEach(b=>{
        const k = b.dataset.face ? 'face':'space';
        b.setAttribute('aria-pressed', state[k]===b.dataset[k]);
      });
      progress();
    }
    function progress(){
      trackSection();
      const f = (innerHeight-article.getBoundingClientRect().top)/article.offsetHeight;
      const pct = Math.min(100,Math.max(0, Math.floor(f*100)))+'%';
      $('#percent').textContent = pct;
      document.documentElement.style.setProperty('--progress',pct);
    }
    paint();
    addEventListener('scroll',progress,{passive:true});
    document.querySelector('.preface')?.addEventListener('toggle',progress);
    addEventListener('resize',progress);
    panel.addEventListener('click',e=>{
      const b = e.target.closest('button');
      if (!b) return;
      const anchor = paras.find(p=>p.getBoundingClientRect().bottom>100);
      const y = anchor?.getBoundingClientRect().top;
      if (b.id==='smaller') state.size--;
      else if (b.id==='larger') state.size++;
      else Object.assign(state,b.dataset);
      paint();
      if(anchor) window.scrollBy({top:anchor.getBoundingClientRect().top-y,behavior:'instant'});
      try { localStorage.setItem('zxl.typesetting',JSON.stringify(state)); } catch {}
    });
    const library = $('#library'), position = $('#position'), thought = $('#thought');
    const notes = $('.notes-toggle');
    function revealNote(){
      if (location.hash === '#notes' && notes) notes.open = true;
      if (!/^#n[0-9]+$/.test(location.hash)) return;
      const note = document.getElementById(location.hash.slice(1));
      if (notes && note) {
        notes.open = true;
        note.scrollIntoView({block:note.offsetHeight>innerHeight-220?'start':'center',behavior:'instant'});
      }
    }
    addEventListener('hashchange',revealNote);
    addEventListener('load',revealNote);
    $('#annotations').onclick = ()=>{
      notes.open = true;
      notes.scrollIntoView({block:'start'});
      notes.querySelector('summary').focus({preventScroll:true});
    };
    function toggleFocus(){
      const top=article.getBoundingClientRect().top;
      const on=document.body.classList.toggle('focused');
      if (top<100) window.scrollBy({top:article.getBoundingClientRect().top-top,behavior:'instant'});
      $('#focus').setAttribute('aria-pressed',on);
      $('#focus em').textContent=on?'退出':'专注';
    }
    $('#focus').onclick = toggleFocus;
    document.addEventListener('keydown',e=>{
      if (e.key==='Escape' && !dialog.open && document.body.classList.contains('focused')) toggleFocus();
    });

    // 全卷共用书签与摘记。每段可保存一条摘记，再次打开可以修改。
    const work=location.pathname.split('/').pop();
    const title=$('.read-head h1').textContent;
    function preview(p){
      const copy=p.cloneNode(true);
      copy.querySelector('.pno').remove();
      return copy.textContent.slice(0,48);
    }
    function openLibrary(memo){
      list.hidden=panel.hidden=true;
      library.hidden=false;
      const kind=memo?'摘记':'书签', key=memo?'zxl.memos':'zxl.bookmarks';
      $('#panel-name').textContent='全卷'+kind;
      const feedback=$('#feedback');
      feedback.textContent='仅保存在本机浏览器中';
      let records=[];
      try {
        records=JSON.parse(localStorage.getItem(key)||'[]').filter(r=>
          /^v1-0(0[1-9]|1[0-8])\.html$/.test(r.work) && /^p[1-9]\d*$/.test(r.id));
      } catch { feedback.textContent='无法读取本机记录'; }
      const selected=getSelection()?.anchorNode?.parentElement?.closest('.para');
      const current=selected || paras.find(p=>p.getBoundingClientRect().bottom>Math.min(190,innerHeight*.32)) || paras.at(-1);
      if(!position.length) paras.forEach((p,i)=>position.add(new Option('第 '+(i+1)+' 段　'+preview(p),p.id)));
      position.value=current.id;
      thought.hidden=!memo;
      const matches=r=>r.work===work && r.id===position.value;
      function refresh(){
        const existing=records.find(matches);
        thought.value=existing?.text||'';
        $('#save-record').textContent=existing&&memo?'更新摘记':'保存'+kind;
        $('#save-record').disabled=!!existing&&!memo;
        const container=$('#records');
        container.replaceChildren();
        for(const r of records){
          const row=document.createElement('div'), link=document.createElement('a'), del=document.createElement('button');
          link.href=r.work+'#'+r.id;
          link.textContent=r.title+' · 第 '+r.id.slice(1)+' 段';
          link.onclick=()=>dialog.close();
          del.textContent='删除';
          del.onclick=()=>{
            if (memo&&!confirm('删除这条摘记？')) return;
            save(records.filter(item=>item!==r),'已删除');
          };
          const body=document.createElement('p');
          body.textContent=r.text || r.preview;
          row.append(link,del,body);
          container.append(row);
        }
      }
      function save(next,message){
        try {localStorage.setItem(key,JSON.stringify(next));}
        catch {feedback.textContent='保存失败，请检查浏览器存储权限或空间';return;}
        records=next;
        feedback.textContent=message;
        refresh();
      }
      position.onchange=refresh;
      $('#save-record').onclick=()=>{
        const id=position.value, text=memo?thought.value.trim():'';
        if (memo&&!text){feedback.textContent='请先填写摘记';thought.focus();return;}
        const record={work,id,title,text,preview:preview(document.getElementById(id))};
        save([record,...records.filter(r=>!matches(r))],kind+'已保存');
      };
      refresh();
      dialog.showModal();
      dialog.scrollTop=0;
    }
    $('#bookmark').onclick=()=>openLibrary(false);
    $('#memo').onclick=()=>openLibrary(true);
    function show(index){
      library.hidden=true;
      list.hidden = !index;
      panel.hidden = index;
      $('#panel-name').textContent = index ? '段落导航' : '阅读排版';
      if (index && !list.children.length) {
        paras.forEach((p,i)=>{
          const a = document.createElement('a');
          a.href = '#'+p.id;
          const num = document.createElement('span');
          num.textContent = String(i+1).padStart(2,'0');
          a.append(num,preview(p));
          a.onclick = ()=>dialog.close();
          list.append(a);
        });
      }
      dialog.showModal();
      if (index) {
        const i = paras.findIndex(p=>p.getBoundingClientRect().bottom>100);
        const item = list.children[i] || list.lastElementChild;
        list.querySelector('[aria-current]')?.removeAttribute('aria-current');
        item.setAttribute('aria-current','location');
        item.focus();
      }
    }
    $('#jump').onclick = ()=>show(true);
    $('#settings').onclick = ()=>show(false);
    dialog.onclick = e=>{if(e.target===dialog)dialog.close();};
  }

})();
