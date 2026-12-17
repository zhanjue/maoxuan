(function(){
  const $ = selector=>document.querySelector(selector);
  const readingKey = 'zxl.reading.v1';
  function readingLog(){
    try {
      return JSON.parse(localStorage.getItem(readingKey) || '[]').filter(r =>
        r && /^v1-0(0[1-9]|1[0-8])\.html$/.test(r.file) && Number.isInteger(r.n) && r.n>0);
    } catch { return []; }
  }
  if ($('.catalog')){
    const rows = Array.from(document.querySelectorAll('.work-row'));
    const filters = document.querySelectorAll('.duration button');
    function filterBy(button){
      filters.forEach(b=>b.setAttribute('aria-pressed', b===button));
      let count = 0;
      for (const row of rows){
        const n = Number(row.dataset.minutes);
        const bucket = n<=15 ? 'short' : n<=30 ? 'medium' : 'long';
        row.hidden = !['all',bucket].includes(button.dataset.time);
        if (!row.hidden) count++;
      }
      document.querySelectorAll('.period-group').forEach(g=>g.hidden=!g.querySelector('.work-row:not([hidden])'));
      $('.duration output').textContent = count+' 篇';
    }
    filters.forEach(b=>b.onclick=()=>filterBy(b));
    const historyList = $('#history-list'), resume = $('.resume'), opener = $('#history-open');
    function showProgress(){
      historyList.replaceChildren();
      resume.hidden = true;
      for (const {file,n} of readingLog()){
        const row = rows.find(r=>r.getAttribute('href')==='works/'+file);
        if (!row || n>Number(row.dataset.paras)) continue;
        const link = document.createElement('a');
        const title = document.createElement('strong'), position = document.createElement('span');
        link.href = row.href+'#p'+n;
        title.textContent = row.querySelector('.tt').textContent;
        position.textContent = '第 '+n+' 段 →';
        link.append(title,position);
        historyList.append(link);
        if (resume.hidden){
          resume.hidden = false;
          resume.href = link.href;
          resume.querySelector('strong').textContent = title.textContent;
          resume.lastElementChild.textContent = position.textContent;
        }
      }
      opener.classList.toggle('marked',!resume.hidden);
      if (resume.hidden) historyList.textContent = '暂无阅读记录。阅读正文后，可在这里继续。';
    }
    opener.onclick=()=>{showProgress(); $('#history').showModal();};
    addEventListener('pageshow',showProgress);
    addEventListener('storage',showProgress);
  }
  const article = $('.article');
  if (article){
    const paras = Array.from(article.children);
    const work = location.pathname.split('/').pop();
    const title = $('.read-head h1').textContent;
    // 在正文到达阅读线后才记进度，打开篇首或折叠导读不覆盖旧记录。
    let saveTimer;
    function saveProgress(){
      clearTimeout(saveTimer);
      const line=parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)+12;
      const box=article.getBoundingClientRect();
      if(box.top>line || box.bottom<=line) return;
      const n=paras.findIndex(p=>p.getBoundingClientRect().bottom>line)+1;
      if(!n) return;
      const entries=readingLog().filter(r=>r.file!==work);
      entries.unshift({file:work,title,n});
      try {localStorage.setItem(readingKey,JSON.stringify(entries));} catch {}
    }
    addEventListener('scroll',()=>{
      clearTimeout(saveTimer);
      saveTimer=setTimeout(saveProgress,250);
    },{passive:true});
    addEventListener('pagehide',saveProgress);
    $('.preface')?.addEventListener('toggle',e=>{
      if(e.target.matches('.source')) dispatchEvent(new Event('resize'));
    },true);
  }
})();
