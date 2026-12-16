/* The homepage reads the same published catalog as the directory. */
(async () => {
  const ok = await TTcatalogReady;
  const track = document.querySelector('#track');
  if (!ok) {
    document.querySelector('.hero-feature').hidden=true;
    track.textContent = 'Не удалось загрузить каталог. Попробуйте обновить страницу.';
    return;
  }
  const recent = TTfeaturedCases();
  track.innerHTML = recent.slice(0, 8).map(caseCard).join('') || '<p>Редакционная подборка готовится.</p>';
  document.querySelector('.creators-gallery').innerHTML = PEOPLE.filter(p=>recent.some(c=>c.creatorId===p.id)).sort((a,b)=>recent.findIndex(c=>c.creatorId===a.id)-recent.findIndex(c=>c.creatorId===b.id)).slice(0, 4).map(p =>
    '<a class="creator-person" href="creator.html?id='+encodeURIComponent(p.id)+'"><div class="creator-portrait">'+(p.avatar_url ? mediaImage(p.avatar_url,p.name) : '<span class="creator-monogram">'+esc(p.initials)+'</span>')+'</div><div class="creator-meta"><h3>'+esc(p.name)+'</h3><span>'+esc(p.tag)+'</span></div></a>'
  ).join('');
  document.querySelector('#prev').onclick = () => document.querySelector('#carousel').scrollBy({left:-364,behavior:'smooth'});
  document.querySelector('#next').onclick = () => document.querySelector('#carousel').scrollBy({left:364,behavior:'smooth'});
  document.querySelector('#searchBtn').onclick = () => { location.href = 'cases.html'; };
  const feature = document.querySelector('.hero-feature');
  const picks = recent;
  if (!picks.length) { feature.hidden=true; return; }
  feature.querySelector('#pickTotal').textContent=String(picks.length);
  let index = 0;
  let timer;
  function show(next) {
    index = (next + picks.length) % picks.length;
    const c = picks[index];
    const art = feature.querySelector('.feature-art');
    art.querySelectorAll('.feature-photo,.feature-dynamic').forEach(el => el.remove());
    const visual = document.createElement('div');
    visual.className='feature-dynamic';
    visual.innerHTML=c.image_urls?.length ? mediaImage(c.image_urls[0],c.title) : esc(c.brandName||c.title);
    art.prepend(visual);
    feature.querySelector('.feature-caption h2').textContent=c.title;
    feature.querySelector('.feature-photo-caption').textContent=c.image_urls?.length?'Оригинал публикации':'Редакционная обложка';
    feature.querySelector('#pickIndex').textContent=String(index+1);
    feature.querySelector('.mini-label').textContent='ДЕКАБРЬ 2026 · '+c.date;
    feature.querySelector('#pickDots').textContent=picks.map((_,i)=>i===index?'●':'○').join(' ');
    const link=feature.querySelector('.feature-arrow');
    link.href='case.html?id='+encodeURIComponent(c.id);
    link.setAttribute('aria-label','Открыть '+c.title);
  }
  function start() { clearInterval(timer); timer=setInterval(()=>show(index+1),10000); }
  feature.querySelector('#pickPrev').onclick=()=>{show(index-1);start();};
  feature.querySelector('#pickNext').onclick=()=>{show(index+1);start();};
  feature.querySelector('.feature-caption').onclick=()=>{location.href='case.html?id='+encodeURIComponent(picks[index].id);};
  feature.addEventListener('mouseenter',()=>clearInterval(timer));
  feature.addEventListener('mouseleave',start);
  feature.addEventListener('focusin',()=>clearInterval(timer));
  feature.addEventListener('focusout',event=>{if(!feature.contains(event.relatedTarget))start();});
  document.addEventListener('visibilitychange',()=>document.hidden?clearInterval(timer):start());
  show(0);
  start();
  TTsync();
})();
