/* Editorial selections use persisted cases and their source links. */
(async () => {
  if (!await TTcatalogReady) return;
  const month = CASES.filter(c => c.featuredMonth === '2026-11-01');
  const favorites = TTfeaturedCases();
  const selections = [
    {id:'december-2026',title:'Декабрь 2026 — бьюти и креатив',lead:'Упаковка как идея, брендовые шоу и игровые механики. Работы с конкретным поводом для обсуждения.',cases:favorites},
    {id:'november-2026',title:'Ноябрь 2026 — идеи для сотрудничества',lead:'PR-распаковки, домашние тренировки и полезные детали клиентского опыта.',cases:month},
    {id:'editors-picks',title:'Любимчики редакции',lead:'Кейсы с конкретной идеей, которую можно обсудить с командой.',cases:favorites},
    {id:'first-pr',title:'Первая PR-рассылка',lead:'Личные истории начинающих авторов и первые подарки от брендов.',cases:CASES.filter(c=>/первая|первой/i.test(c.title))}
  ];
  const card = x => '<a class="archive-card" href="article.html?id='+x.id+'">'+art('Редакционная подборка','green','TAG TALK.')+'<h2>'+esc(x.title)+'</h2><p>'+esc(x.lead)+'</p><p>'+x.cases.length+' кейсов</p></a>';
  const grid = document.querySelector('#articleGrid');
  if(grid)grid.insertAdjacentHTML('afterbegin',selections.filter(x=>x.cases.length).map(card).join(''));
  const home=document.querySelector('.editorial-grid');
  if(home)home.innerHTML=selections.filter(x=>x.cases.length&&["december-2026","editors-picks"].includes(x.id)).map(card).join('');
  const selected=selections.find(x=>x.id===new URLSearchParams(location.search).get('id'));
  const detail=document.querySelector('#detailArticle');
  const renderCatalogDetail=renderDetail;
  renderDetail=function(){
    renderCatalogDetail();
    if(detail&&selected)detail.innerHTML='<a class="back-link" href="media.html">Все материалы</a><h1>'+esc(selected.title)+'</h1><p class="detail-lead">'+esc(selected.lead)+'</p><p>Редакционный выбор TAG TALK. Даты и показатели относятся к исходным публикациям. Оценка приёмов отражает мнение редакции.</p><div class="archive-grid">'+selected.cases.map(caseCard).join('')+'</div>';
    TTsync();
  };
  renderDetail();
})();
