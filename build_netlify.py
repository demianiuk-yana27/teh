# Cloudflare rebuild trigger: verified five-reply test queue (2026-11-09).
# Restore full positive reviews UI after overlapping deployment (2026-11-09).
# Cloudflare refresh: guarded 3-reply queue (2026-11-09).
# Cloudflare deployment refresh: manual absent-reply journal status (2026-11-09).
# Deployment refresh: positive reply queue UI (2026-11-09).
from pathlib import Path

p = Path('netlify/index.html')
if not p.exists():
    raise SystemExit('netlify/index.html is missing')

s = p.read_text(encoding='utf-8')
required = ['id="scripts"','id="techfaq"','id="ktv"','id="reviews"','id="dorobky"','id="ordercount"','id="negative-reviews"','id="negative-analytics"']
missing = [marker for marker in required if marker not in s]
if missing:
    raise SystemExit('Missing required sections: ' + ', '.join(missing))

# Site branding.
s = s.replace('<title>Asteril Automation</title>', '<title>Технічний відділ</title>', 1)
s = s.replace('<h1>Asteril Automation</h1>', '<h1>Технічний відділ</h1>', 1)

# The top bar now contains a persistent light/dark theme switch.
s = s.replace(
    '<div class="search">⌕ &nbsp; Пошук по базі...</div>',
    '<button id="themeToggle" type="button" class="theme-toggle" aria-label="Увімкнути темну тему" '
    'aria-pressed="false"><span class="theme-toggle-icon">🌙</span><span class="theme-toggle-label">Темна тема</span></button>',
    1,
)
render_ready_script = """<script>
(function(){
 let running=false;
 window.checkRenderReady=async function(){
  if(running)return;
  running=true;
  const button=document.getElementById('renderReadyButton');
  if(!button){running=false;return}
  button.disabled=true;
  const started=Date.now(),maxMs=150000;
  let attempt=0,last='Сервер запускається';
  try{
   while(Date.now()-started<maxMs){
    attempt++;
    button.textContent='⏳ Запускаємо Render… ('+Math.floor((Date.now()-started)/1000)+' с)';
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),22000);
    try{
     const res=await fetch('/api/healthz?check='+Date.now(),{cache:'no-store',signal:controller.signal});
     const type=res.headers.get('content-type')||'';
     if(res.ok&&type.includes('application/json')){
      const data=await res.json();
      if(data.status==='ok'&&data.service==='teh-new'){
       button.textContent='🟢 Render готовий до роботи';
       return;
      }
     }
     if(type.includes('text/html')&&(res.status===403||res.status===429||res.status===503)){
      last='Cloudflare повернув сторінку перевірки (HTTP '+res.status+')';
     }else last='HTTP '+res.status;
    }catch(e){last=e.name==='AbortError'?'Сервер ще прокидається':e.message}
    finally{clearTimeout(timer)}
    await new Promise(resolve=>setTimeout(resolve,4000));
   }
   button.textContent='🔴 Render недоступний — повторити';
   alert('Не вдалося підтвердити готовність Render за 2,5 хвилини. '+last+'. Спробуйте ще раз пізніше. Якщо Cloudflare вимагає перевірку браузера, її потрібно пройти вручну.');
  }finally{running=false;button.disabled=false}
 };
 // Start the wake-up check once per page load, without user interaction.
 // It only performs safe GET requests to /api/healthz; never starts exports or sends replies.
 const autoWake=()=>{if(document.getElementById('renderReadyButton'))window.checkRenderReady()};
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',autoWake,{once:true});
 else autoWake();
})();
</script>"""
s = s.replace('</body>', render_ready_script + '</body>', 1)

# Shared manager task board navigation.
s = s.replace('<div class="section-label">Відділи</div>', '<div class="section-label">Відділи</div><div class="navitem" data-view="task-board">📋 Дошка задач</div><div class="navitem" data-view="quick-requests">🐿️ Швидка подача запитів</div>', 1)

# Retire the unused standalone response templates page and menu entry.
s = s.replace('<div class="sub" data-view="templates">▤ Шаблони відповідей</div>', '', 1)
s = s.replace('<section class="view" id="templates"><div class="empty"><h2>Шаблони відповідей</h2></div></section>', '', 1)

# Home dashboard: direct shortcuts to the existing sections (no duplicate workflows).
home_dashboard = """<section class="view" id="home">
<div class="pagehead"><div class="pageicon">🏠</div><div><h2>Головна</h2><p>Усі потрібні інструменти та інструкції — в одному місці.</p></div></div>
<div class="home-welcome"><div class="home-welcome-icon">✨</div><div><h3>З чого почнемо?</h3><p>Оберіть потрібний напрямок — і одразу переходьте до роботи.</p></div></div>
<div class="home-quick-group"><div class="home-group-heading"><h3>📚 База знань</h3><p>Підказки та готові інструкції</p></div><div class="home-quick-grid">
<button class="home-shortcut" data-target-view="scripts"><span class="home-shortcut-icon">💬</span><strong>Скрипти для переписок</strong><small>Відповіді та формулювання для клієнтів</small></button>
<button class="home-shortcut" data-target-view="call-scripts"><span class="home-shortcut-icon">☎️</span><strong>Скрипти для дзвінка</strong><small>Готові сценарії розмов</small></button>
<button class="home-shortcut" data-target-view="refusal-work"><span class="home-shortcut-icon">🚫</span><strong>Робота з відмовою</strong><small>Аргументи та заперечення</small></button>
<button class="home-shortcut" data-target-view="techfaq"><span class="home-shortcut-icon">❔</span><strong>Питання про техвідділ</strong><small>Поширені питання та відповіді</small></button>
</div></div>
<div class="home-quick-group"><div class="home-group-heading"><h3>🎓 Навчання</h3><p>Матеріали для роботи та стажування</p></div><div class="home-quick-grid">
<button class="home-shortcut" data-target-view="training"><span class="home-shortcut-icon">📖</span><strong>Навчальні матеріали</strong><small>Інструкції, фото та відео</small></button>
<button class="home-shortcut" data-target-view="boxes"><span class="home-shortcut-icon">📦</span><strong>Коробки</strong><small>Підбір коробок і пакування</small></button>
<button class="home-shortcut" data-target-view="order-rules"><span class="home-shortcut-icon">🔄</span><strong>Скасування й об’єднання</strong><small>Правила роботи із замовленнями</small></button>
<button class="home-shortcut" data-target-view="call-training"><span class="home-shortcut-icon">📞</span><strong>Стажування на продзвін</strong><small>Відгуки, КТВ, Бурундуки + Розетка</small></button>
<button class="home-shortcut" data-target-view="operations-training"><span class="home-shortcut-icon">👥</span><strong>Стажування на операційного менеджера</strong><small>Щоденні та інтервальні завдання</small></button>

</div></div>
<div class="home-quick-group"><div class="home-group-heading"><h3>📞 Продзвін</h3><p>Робочі процеси для команди</p></div><div class="home-quick-grid">
<button class="home-shortcut" data-target-view="ktv"><span class="home-shortcut-icon">📦</span><strong>КТВ</strong><small>Підготовка вивантаження</small></button>
<button class="home-shortcut" data-target-view="reviews"><span class="home-shortcut-icon">⭐</span><strong>Відгуки</strong><small>Робота з відгуками покупців</small></button>
</div></div>
<div class="home-quick-group"><div class="home-group-heading"><h3>👥 Операційні менеджери</h3><p>Щоденні задачі та звітність</p></div><div class="home-quick-grid">
<button class="home-shortcut" data-target-view="dorobky"><span class="home-shortcut-icon">🛠️</span><strong>Доробки</strong><small>Операційне вивантаження</small></button>
<button class="home-shortcut" data-target-view="ordercount"><span class="home-shortcut-icon">📊</span><strong>Звіт за замовленнями</strong><small>Кількість замовлень</small></button>
</div></div>
<div class="home-quick-group"><div class="home-group-heading"><h3>⭐ Негативні відгуки</h3><p>Вивантаження та аналітика</p></div><div class="home-quick-grid">
<button class="home-shortcut" data-target-view="negative-reviews"><span class="home-shortcut-icon">⭐</span><strong>Вивантаження негативних відгуків</strong><small>Відгуки для опрацювання</small></button>
<button class="home-shortcut" data-target-view="negative-analytics"><span class="home-shortcut-icon">📈</span><strong>Аналітика негативних відгуків</strong><small>Показники роботи з відгуками</small></button>
</div></div>
<div class="home-quick-group"><div class="home-group-heading"><h3>📋 Робочі інструменти</h3><p>Планування та контроль задач</p></div><div class="home-quick-grid">
<button class="home-shortcut" data-target-view="task-board"><span class="home-shortcut-icon">📋</span><strong>Дошка задач</strong><small>Задачі, терміни та прогрес</small></button>\n<button class="home-shortcut" data-target-view="quick-requests"><span class="home-shortcut-icon">🐿️</span><strong>Швидка подача запитів</strong><small>Бурундуки та зміни з ТТН</small></button>
</div></div>
</section>"""
s = s.replace('<section class="view active" id="home"><div class="empty"><h2>Головна</h2><p>Оберіть потрібний розділ у меню.</p></div></section>', home_dashboard.replace('class="view" id="home"', 'class="view active" id="home"'), 1)

# Product catalog and FAQ feature temporarily disabled; source and D1 data retained.

# Boss dashboard: separate section; the API enforces the boss role server-side.
s = s.replace('<div class="section-label">Відділи</div>', '<div class="section-label">Відділи</div><div class="navitem" data-view="boss-dashboard">📊 Дашборд керівника</div>', 1)
s = s.replace('</main>', '<section class="view" id="boss-dashboard"><div class="pagehead"><div class="pageicon">📊</div><div><h2>Дашборд керівника</h2><p>Статистика, історія вигрузок та виконані задачі.</p></div></div><div id="bossDashboard"></div></section></main>', 1)

# TTN workflow is isolated under Operational Managers.
s = s.replace('data-view="dorobky">• Доробки</div>', 'data-view="dorobky">• Доробки</div><div class="sub" data-view="ttn">• Зміни з ТТН</div>', 1)
s = s.replace('</main>', '<section class="view" id="ttn"><div class="pagehead"><div class="pageicon">📦</div><div><h2>Зміни з ТТН</h2><p>Неопрацьовані запити, листи та передача Богдану.</p></div></div><div id="ttnApp"></div></section></main>', 1)


# Buyer questions: manager-approved reply workspace, no automatic publication.
questions_html = """<section class="view" id="buyer-questions">
<div class="pagehead"><div class="pageicon">💬</div><div><h2>Запитання покупців</h2><p>Зібрати запитання, підготувати всі відповіді та зберегти шаблони</p></div></div>
<div class="card" style="max-width:1080px">
<h3>Запитання з усіх магазинів</h3>
<p style="color:#64748b">Менеджер самостійно пише відповіді. ШІ вимкнено. Чернетки поки зберігаються в цьому браузері; шаблони та результати відправлення — у спільному сховищі Google Sheets.</p>
<button class="run" type="button" id="buyerLoadBtn" onclick="buyerLoadQuestions()">🔄 Зібрати запитання</button>
<div id="buyerQuestionsStatus" role="status" style="margin:12px 0;white-space:pre-wrap"></div>
<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:14px 0">
<strong id="buyerDraftCounter">Підготовлено 0 із 0</strong>
<button class="run" id="buyerSendAllBtn" type="button" onclick="buyerSendAll()" style="background:#0f766e">📤 Відправити всі підготовлені</button><button class="run" id="buyerStopBtn" type="button" onclick="buyerStopSending()" style="background:#64748b" disabled>⏹ Зупинити після поточного</button>
</div>
<div id="buyerSendStatus" role="status" style="margin:10px 0;white-space:pre-wrap"></div><div id="buyerQuestionsList" style="display:grid;gap:12px;margin:12px 0 24px"></div>
<h3>📋 Шаблони відповідей</h3>
<p style="color:#64748b;font-size:13px">Шаблони зберігаються у спільній Google Таблиці та доступні всім менеджерам.</p>
<div id="buyerTemplatesList" style="display:grid;gap:8px"></div>
</div></section>"""
s = s.replace('</main>', questions_html + '</main>', 1)
questions_script = """<script>
(function(){
 const DRAFTS='teh-buyer-drafts-v2',TEMPLATES='teh-buyer-templates-v2',RESULTS='teh-buyer-send-results-v1';
 let questions=[],failures=0,loading=false,sending=false,stopRequested=false;
 function read(key){try{const v=JSON.parse(localStorage.getItem(key)||'{}');return v&&typeof v==='object'?v:{}}catch(e){return {}}}
 let drafts=read(DRAFTS),templates=read(TEMPLATES),results=read(RESULTS),storeReady=true,draftSaveTimers={};
 async function buyerSaveDraft(id,text){
   persist(DRAFTS,drafts);
   const response=await fetch('/questions/drafts',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:id,text})});
   const data=await response.json();
   if(!response.ok||data.status!=='ok')throw Error(data.message||'D1 недоступна');
 }
 async function buyerLoadD1Drafts(){
   const response=await fetch('/questions/drafts',{cache:'no-store'});
   const data=await response.json();
   if(!response.ok||data.status!=='ok')throw Error(data.message||'D1 недоступна');
   const remote=data.items||{},local=read(DRAFTS);
   // Existing browser drafts take precedence; do not silently lose unsynced text.
   drafts={...Object.fromEntries(Object.entries(remote).map(([k,v])=>[k,String(v.text||'')])),...local};
   persist(DRAFTS,drafts);
   renderQuestions();
   // Import any previously local-only drafts without blocking normal work.
   for(const [k,text] of Object.entries(local)){
     if(String(text||'').trim() && !(k in remote))buyerSaveDraft(k,text).catch(()=>{});
   }
 }
 async function buyerImportDrafts(){
   
   const local=read(DRAFTS),keys=Object.keys(local).filter(k=>String(local[k]||'').trim());
   if(!keys.length)return alert('Локальних чернеток немає.');
   if(!confirm('Перенести '+keys.length+' чернеток у спільне сховище?'))return;
   let count=0;
   for(const k of keys){try{await buyerSaveDraft(k,local[k]);count++}catch(e){alert('Перенесено '+count+'. '+e.message);break}}
   alert('Перенесено чернеток: '+count);
 }
 window.buyerImportDrafts=buyerImportDrafts;
 async function loadStore(){
   const res=await fetch('/api/questions/store',{cache:'no-store'});
   const data=await res.json();
   if(!res.ok||data.status!=='ok')throw Error(data.message||'Спільне сховище недоступне');
   templates={...(data.templates||{}),...templates};results={...(data.results||{}),...results};persist(RESULTS,results);
   storeReady=true;persist(TEMPLATES,templates);
   renderTemplates();renderQuestions();
 }
 async function saveStore(action,name,text){
   const res=await fetch('/api/questions/store',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,name,text})});
   const data=await res.json();
   if(!res.ok||data.status!=='ok')throw Error(data.message||'Не вдалося зберегти у сховищі');
 }
 function persist(key,data){try{localStorage.setItem(key,JSON.stringify(data));return true}catch(e){alert('Не вдалося зберегти дані в браузері.');return false}}
 const el=id=>document.getElementById(id);
 function node(tag,text){const x=document.createElement(tag);if(text!==undefined)x.textContent=text;return x}
 function button(text,fn){const b=node('button',text);b.type='button';b.style.cssText='padding:8px 12px;margin:4px 6px 4px 0;border-radius:8px;cursor:pointer';b.addEventListener('click',fn);return b}
 function key(q){return String(q.company_id)+':'+String(q.id)}
 function count(){
   const ready=questions.filter(q=>String(drafts[key(q)]||'').trim()&&(!results[key(q)]||results[key(q)].status==='manually_absent')).length;
   el('buyerDraftCounter').textContent='Підготовлено '+ready+' із '+questions.length;
 }
 function templatePicker(q,area){
   const sel=node('select');sel.style.cssText='padding:8px;max-width:100%;margin:6px 8px 6px 0';
   sel.append(new Option('Вставити шаблон…',''));
   Object.keys(templates).sort().forEach(name=>sel.append(new Option(name,name)));
   sel.addEventListener('change',()=>{
     if(!sel.value)return;
     if(area.value.trim()&&!confirm('Замінити поточну відповідь текстом шаблону?')){sel.value='';return}
     area.value=templates[sel.value];area.dispatchEvent(new Event('input'));sel.value='';
   });
   return sel;
 }
 async function saveTemplate(area){
   const content=area.value.trim();
   if(!content)return alert('Спочатку напишіть відповідь.');
   const name=prompt('Назва нового шаблону:');
   if(!name||!name.trim())return;
   const title=name.trim().slice(0,100);
   if(templates[title]&&!confirm('Перезаписати шаблон «'+title+'»?'))return;
   if(!storeReady)return alert('Спільне сховище недоступне.');
   try{templates[title]=content;persist(TEMPLATES,templates);renderTemplates();renderQuestions()}
   catch(e){alert('Не збережено: '+e.message)}
 }
 function renderTemplates(){
   const box=el('buyerTemplatesList');box.replaceChildren();
   const names=Object.keys(templates).sort();
   if(!names.length){box.append(node('p','Поки немає збережених шаблонів.'));return}
   for(const name of names){
     const item=node('div');item.style.cssText='padding:10px;border:1px solid #dbe5f1;border-radius:8px';
     item.append(node('strong',name),node('p',templates[name]));
     item.append(button('🗑 Видалити',async()=>{if(!confirm('Видалити шаблон «'+name+'»?'))return;
       try{await saveStore('delete_template',name,'');delete templates[name];renderTemplates();renderQuestions()}
       catch(e){alert('Не вдалося видалити: '+e.message)}
     }));
     box.append(item);
   }
 }
 function renderQuestions(){
   const box=el('buyerQuestionsList');box.replaceChildren();
   for(const q of questions){
     const id=key(q),card=node('article');card.style.cssText='padding:14px;background:#fff;border:1px solid #dbe5f1;border-radius:12px';
     card.append(node('strong',(q.shop_name||'Магазин')+' · '+(q.product_name||'Товар')));
     const details=node('div');details.style.cssText='display:flex;align-items:center;gap:12px;margin:10px 0;flex-wrap:wrap';
     if(q.product_image&&q.product_image.startsWith('https://')){
       const img=node('img');img.src=q.product_image;img.alt=q.product_name||'Товар';
       img.loading='lazy';img.style.cssText='width:76px;height:76px;object-fit:contain;border-radius:8px';details.append(img);
     }
     if(q.product_url&&q.product_url.startsWith('https://')){
       const a=node('a','🔗 Переглянути товар');a.href=q.product_url;a.target='_blank';a.rel='noopener noreferrer';details.append(a);
     }
     card.append(details,node('p',q.text||''));
     const meta=node('p',(q.author||'Покупець')+' · '+(q.date||''));meta.style.color='#64748b';card.append(meta);
     const label=node('label','Відповідь менеджера:');label.style.fontWeight='600';card.append(label);
     const area=node('textarea');area.rows=3;area.placeholder='Напишіть відповідь українською…';
     area.style.cssText='display:block;width:100%;box-sizing:border-box;padding:10px;margin:8px 0;border:1px solid #cbd5e1;border-radius:8px';
     area.value=String(drafts[id]||'');
     area.addEventListener('input',()=>{
       drafts[id]=area.value;persist(DRAFTS,drafts);count();
       clearTimeout(draftSaveTimers[id]);
       draftSaveTimers[id]=setTimeout(async()=>{
         try{await buyerSaveDraft(id,area.value)}
         catch(e){el('buyerSendStatus').textContent='⚠️ Чернетку не синхронізовано: '+e.message}
       },1200);
     });
     card.append(area,templatePicker(q,area),button('💾 Створити шаблон із відповіді',()=>saveTemplate(area)));
     const send=button('📤 Відправити цю відповідь',async()=>{
       const answer=area.value.trim();
       if(!answer)return alert('Напишіть відповідь.');
       if(!storeReady)return alert('Спільне сховище недоступне.');
       if(results[id]&&results[id].status!=='manually_absent')return alert('Для цього запитання вже є запис про відправлення або невизначений результат. Перевірте його в Prom.');
       if(q.can_comment===false)return alert('Prom не дозволяє коментувати це запитання.');
       if(!confirm('УВАГА: відповідь буде РЕАЛЬНО опублікована в Prom.\\n\\nМагазин: '+q.shop_name+'\\nТовар: '+q.product_name+'\\nЗапитання: '+q.text+'\\n\\nВідповідь: '+answer+'\\n\\nПідтверджуєте?'))return;
       send.disabled=true;state.textContent='⏳ Відправляємо…';
       results[id]={status:'review',message:'Спроба розпочата; перевірте Prom перед повтором.'};persist(RESULTS,results);
       try{
         const res=await fetch('/api/questions/send-one',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({company_id:q.company_id,thread_id:q.id,comment:answer,confirmed:true})});
         const result=await res.json();
         if(result.status==='sent'){
           state.textContent='✅ Опубліковано в Prom. ID коментаря: '+result.comment_id;
           results[id]={status:'sent',comment_id:result.comment_id};
           send.textContent='✅ Відправлено';delete drafts[id];persist(DRAFTS,drafts);buyerSaveDraft(id,'').catch(()=>{});count();
         }else{
           state.textContent='⚠️ '+(result.message||'Не вдалося підтвердити публікацію. Перевірте в Prom.');
           results[id]={status:'review',message:result.message||'Перевірте Prom'};count();
         }
       }catch(e){state.textContent='⚠️ Невідомий результат. Перевірте Prom перед повтором.';count()}finally{persist(RESULTS,results)}
     });
     card.append(send);
     if(results[id]&&results[id].status!=='manually_absent'){send.disabled=true;send.textContent=results[id].status==='sent'?'✅ Відправлено':'⚠️ Потрібна перевірка';}
     if(results[id]?.status==='review'){
       const absent=button('❌ Перевірила в Prom — відповіді немає',()=>{
         if(sending)return alert('Дочекайтеся завершення поточного відправлення.');
         if(!confirm('Підтверджуєте, що відкрили саме магазин «'+q.shop_name+'», перевірили запитання та впевнилися, що відповіді в Prom немає? Повторна спроба може створити дублікат, якщо відповідь зʼявиться пізніше.'))return;
         const prior=results[id];
         results[id]={status:'manually_absent',message:'Відсутність відповіді підтверджена вручну; повтор дозволено після серверної перевірки.',checked_at:new Date().toISOString(),previous_attempt:prior};
         if(!persist(RESULTS,results)){results[id]=prior;return}
         renderQuestions();
       });
       card.append(absent);
     }
     const state=node('small',q.can_comment===false?'⚠️ Prom не дозволяє коментувати це запитання.':'Чернетка зберігається локально. Не відправлено.');
     if(results[id])state.textContent=results[id].status==='sent'?'✅ Опубліковано в Prom. ID коментаря: '+results[id].comment_id:results[id].status==='manually_absent'?'✅ Відсутність відповіді підтверджено вручну. Можна повторити відправлення.':'⚠️ '+(results[id].message||'Перевірте Prom перед повтором.');
     state.style.cssText='display:block;color:#64748b;margin-top:6px';card.append(state);box.append(card);
   }
   count();
 }
 window.buyerLoadQuestions=async function(){
   if(loading)return;
   loading=true;el('buyerLoadBtn').disabled=true;
   const status=el('buyerQuestionsStatus');status.textContent='⏳ Збираємо запитання…';
   questions=[];failures=0;const seen=new Set();let shops=0;const failureDetails=[];
   const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
   try{
     for(let offset=0;offset<150;offset++){
       let data=null,lastError='',throttled=false,fatal=false;
       for(let attempt=1;attempt<=3;attempt++){
         let waitHint=0;
         try{
           const response=await fetch('/api/questions/shops-batch',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({offset,page:1}),cache:'no-store'});
           const contentType=response.headers.get('content-type')||'';
           const retryAfter=response.headers.get('retry-after');
           if(retryAfter){
             const seconds=Number(retryAfter);
             waitHint=Number.isFinite(seconds)?seconds*1000:Math.max(0,Date.parse(retryAfter)-Date.now());
           }
           if(response.status===502||response.status===500||response.status===504){
             fatal=true;
             let message='';
             if(contentType.includes('application/json')){try{const body=await response.json();message=(body.message||'')+(body.error_type?' ['+body.error_type+']':'')}catch(_){}}
             throw Error('HTTP '+response.status+(message?' — '+message:' — помилка сервера або проксі'));
           }
           if(response.status===429||response.status===503){
             throttled=true;
             const proxy=response.headers.get('x-tech-proxy-handled');
             const upstream=response.headers.get('x-tech-upstream-status');
             const source=proxy==='pages-function'
               ? 'відповідь Render (через проксі'+(upstream?', upstream '+upstream:'')+')'
               : 'відповідь на рівні Cloudflare/маршрутизації (проксі не підтверджено)';
             throw Error('HTTP '+response.status+' — '+source);
           }
           if(!contentType.includes('application/json')){
             if(response.status===403&&contentType.includes('text/html')){
               fatal=true;
               throw Error('Cloudflare вимагає перевірку браузера (HTTP 403)');
             }
             fatal=true;
             throw Error('HTTP '+response.status+' (не JSON)');
           }
           const result=await response.json();
           if(!response.ok||result.status==='error'){
             if(response.status>=500||result.status==='error')fatal=true;
             throw Error(result.message||'HTTP '+response.status);
           }
           data=result;break;
         }catch(e){
           lastError=e.message;
           if(fatal)break;
           if(attempt<3){
             const delay=throttled?Math.max(waitHint,Math.min(60000,3000*Math.pow(2,attempt-1))):Math.min(15000,1500*attempt);
             status.textContent='⏳ Магазин №'+(offset+1)+': повтор '+attempt+'/8. '+lastError+'. Очікування '+Math.ceil(delay/1000)+' с…';
             await sleep(delay+Math.floor(Math.random()*700));
           }
         }
       }
       if(!data){
         if(fatal||throttled){
           failures++;
           status.textContent='⛔ Збір зупинено на магазині №'+(offset+1)+': '+lastError+'. Уже зібрано '+questions.length+' запитань. Це помилка сервера/з’єднання, а не ознака відсутності запитань у магазині.';
           return;
         }
         failures++;status.textContent='⚠️ Магазин №'+(offset+1)+' не вдалося прочитати після 3 спроб: '+lastError+'. Продовжуємо.';
         continue;
       }
       if(data.done)break;
       shops++;
       if(data.status!=='ok'){
         failures++;
         failureDetails.push({shop:data.shop_name||('магазин №'+(offset+1)),stage:data.stage||'невідомий етап',reason:data.reason||data.error||data.message||data.status});
       }
       for(const q of data.questions||[]){
         const id=key(q);if(seen.has(id))continue;
         seen.add(id);questions.push(q);
       }
       status.textContent='⏳ Перевірено магазинів: '+shops+'; запитань: '+questions.length+'; неповних перевірок: '+failures;
       if(shops>=data.total_shops)break;
       await sleep(1800);
     }
     const diagnostic=failureDetails.length
       ? '\\nПричини: '+[...new Set(failureDetails.map(x=>x.stage+' — '+x.reason))].slice(0,4).join('; ')
         +'\\nПриклади магазинів: '+failureDetails.slice(0,5).map(x=>x.shop).join(', ')
       : '';
     status.textContent=(failures?'⚠️':'✅')+' Магазинів: '+shops+'; запитань: '+questions.length+'; неповних перевірок: '+failures+'.'+diagnostic;
   }catch(e){status.textContent='⚠️ Збір перервано: '+e.message+'. Завантажено '+questions.length+' запитань.'}
   finally{renderQuestions();loading=false;el('buyerLoadBtn').disabled=false}
 };
 window.buyerImportLocalTemplates=async function(){
   if(!storeReady)return alert('Спільне сховище недоступне.');
   const old=read(TEMPLATES);
   const entries=Object.entries(old).filter(([name,value])=>name&&typeof value==='string'&&value.trim()&&!templates[name]);
   if(!entries.length)return alert('Нових локальних шаблонів для перенесення немає.');
   if(!confirm('Перенести '+entries.length+' шаблонів зі старого браузера до спільної таблиці? Існуючі спільні шаблони не перезаписуватимуться.'))return;
   let imported=0;
   for(const [name,value] of entries){
     try{await saveStore('save_template',name,value);templates[name]=value;imported++}
     catch(e){alert('Перенесено '+imported+'. Помилка: '+e.message);break}
   }
   renderTemplates();renderQuestions();
   alert('Перенесено шаблонів: '+imported);
 };
 window.buyerStopSending=function(){stopRequested=true;el('buyerSendStatus').textContent='⏹ Зупинка після поточної відповіді…';};
 window.buyerSendAll=async function(){
   if(sending||loading)return;
   // Sending must not depend on Google Sheets.
   const ready=questions.filter(q=>String(drafts[key(q)]||'').trim()&&(!results[key(q)]||results[key(q)].status==='manually_absent')&&q.can_comment!==false);
   if(!ready.length)return alert('Немає підготовлених відповідей для відправлення. Запитання з невизначеним результатом потрібно перевірити в Prom.');
   const preview=ready.slice(0,8).map(q=>'• '+q.shop_name+': '+q.text.slice(0,90)).join('\\n');
   if(!confirm('УВАГА: '+ready.length+' відповідей будуть РЕАЛЬНО опубліковані в Prom по черзі.\\n\\n'+preview+(ready.length>8?'\\n…':'')+'\\n\\nПеревірили тексти, магазини та запитання? Підтвердити публікацію?'))return;
   sending=true;stopRequested=false;
   const status=el('buyerSendStatus'),sendBtn=el('buyerSendAllBtn'),stopBtn=el('buyerStopBtn');
   sendBtn.disabled=true;stopBtn.disabled=false;el('buyerLoadBtn').disabled=true;
   let sent=0,failed=0;
   try{
     for(const q of ready){
       if(stopRequested)break;
       const id=key(q),answer=String(drafts[id]||'').trim();
       if(!answer||(results[id]&&results[id].status!=='manually_absent'))continue;
       results[id]={status:'review',message:'Відправлення розпочато. Якщо сторінку закрито, перевірте Prom.'};
       persist(RESULTS,results); // Keep ambiguous attempts in this browser before POST.
       status.textContent='⏳ Опрацьовано '+(sent+failed)+' із '+ready.length+'; успішно: '+sent+'; перевірити: '+failed+'. Зараз: '+q.shop_name;
       try{
         const response=await fetch('/api/questions/send-one',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({company_id:q.company_id,thread_id:q.id,comment:answer,confirmed:true})});
         const data=await response.json();
         if(data.status==='sent'&&data.comment_id){
           results[id]={status:'sent',comment_id:data.comment_id};
           delete drafts[id];persist(DRAFTS,drafts);buyerSaveDraft(id,'').catch(()=>{});sent++;
         }else{
           results[id]={status:'review',message:data.message||'Невідомий результат'};
           failed++;stopRequested=true;
         }
       }catch(e){results[id]={status:'review',message:'Можливо, запит надіслано. Перевірте Prom перед повтором.'};failed++;stopRequested=true;}
       persist(RESULTS,results);renderQuestions();
     }
     status.textContent='🏁 Успішно: '+sent+'; потребують перевірки: '+failed+'. '+(stopRequested?'Чергу зупинено.':'Чергу завершено.')+' Повторно невизначені запити автоматично не надсилаються.';
   }finally{sending=false;sendBtn.disabled=false;stopBtn.disabled=true;el('buyerLoadBtn').disabled=false;renderQuestions();}
 };
 buyerLoadD1Drafts().catch(e=>{el('buyerSendStatus').textContent='ℹ️ D1 тимчасово недоступна, чернетки залишаються в браузері. Відправлення доступне.'});
 renderTemplates();count();
})();
</script>"""
s = s.replace('</body>', questions_script + '</body>', 1)

# Positive reviews: isolated read-only preview under Operational Managers.
s = s.replace('data-view="dorobky">• Доробки</div>',
              'data-view="dorobky">• Доробки</div><div class="sub" data-view="positive-reviews">• Позитивні відгуки</div>', 1)
s = s.replace('data-view="positive-reviews">• Позитивні відгуки</div>',
              'data-view="positive-reviews">• Позитивні відгуки</div><div class="sub" data-view="buyer-questions">• Запитання покупців</div>', 1)
s = s.replace('data-target-view="dorobky"><span',
              'data-target-view="dorobky"><span', 1)
positive_html = """<section class="view" id="positive-reviews"><div class="pagehead"><div class="pageicon">⭐</div><div><h2>Позитивні відгуки</h2><p>Попередній перегляд і виключення перед автоматичними відповідями</p></div></div>
<div class="card"><h3>Збір відгуків</h3><p>Перегляньте текст покупця та позначте прапорцем відгуки, які потребують індивідуальної відповіді. Збираємо з усіх активних магазинів (TRUE) у Google Sheets. Автоматичне надсилання вимкнено.</p>
<div class="positive-toolbar"><div class="positive-date"><label for="positiveDay">Дата відгуків</label><input type="date" id="positiveDay"/></div>
<div class="positive-actions">
<button class="run" type="button" onclick="loadPositivePreview(this)">🔎 Зібрати з усіх магазинів</button>
<button class="run secondary" type="button" onclick="refreshPositivePreview(this)">🔄 Оновити відгуки за цю дату</button>
<button class="run secondary" type="button" onclick="retryPositiveFailed(this)">🔄 Повторити невдалі</button>
<button class="run neutral" type="button" onclick="positiveLoadSharedDay()">☁️ Завантажити спільні результати</button>
</div></div>


<div style="margin-top:18px;padding:16px;border:1px solid #dbe3ee;border-radius:12px">
<h3>🧪 Перевірка майбутніх відповідей — без публікації</h3>
<p style="font-size:13px;color:#64748b">Вставте ваші готові шаблони: один шаблон на рядок. Шаблони зберігаються у спільній Google Таблиці. Натисніть «Підготувати план», щоб побачити, який текст дістанеться кожному відгуку. Жодних повідомлень у Prom не надсилаємо.</p>

<textarea id="positiveTemplates" rows="5" style="width:100%;box-sizing:border-box;border:1px solid #cbd5e1;border-radius:8px;padding:10px" placeholder="Один шаблон відповіді на рядок"></textarea>
<div class="positive-actions positive-plan-actions"><button class="run" type="button" onclick="positiveBuildDrafts(this)">📝 Підготувати план відповідей</button></div>
<div style="margin:14px 0;padding:12px;border:1px solid #e2e8f0;border-radius:10px">
<strong>Контрольована черга відповідей — до всіх доступних відгуків</strong>
<p style="font-size:12px;color:#64748b">Після кожної відповіді сервер звіряє точний текст у Prom. Помилки окремих відгуків зберігаються в журналі, черга переходить далі без автоматичного повтору. За HTTP 429 додається захисна пауза. Журнал поки лише в цьому браузері — не запускайте одночасно з інших пристроїв.</p>
<label for="positiveBatchLimit">Кількість</label> <select id="positiveBatchLimit" style="padding:9px;border:1px solid #cbd5e1;border-radius:7px"><option value="10">10</option><option value="25">25</option><option value="50">50</option><option value="all">Усі доступні</option></select>
<div class="positive-queue-actions positive-queue-launch">
<button class="run" type="button" onclick="positiveStartQueue()">🚀 Запустити підтверджену чергу</button>
<button class="run secondary" type="button" onclick="positiveStopQueue()">⏹ Зупинити після поточного</button>
</div>
<div class="status" id="positiveQueueStatus"></div><div style="margin-top:10px"><div class="positive-journal-actions"><button class="run neutral" type="button" onclick="positiveToggleJournal(this)" aria-expanded="false">📋 Показати журнал спроб</button><button class="run neutral" type="button" onclick="positiveExportJournal()">⬇️ Експорт журналу JSON</button></div><div id="positiveJournalView" style="margin-top:8px;display:none"></div></div>
</div><div class="status" id="positiveDraftStatus"></div><div id="positiveDraftList"></div>
</div>
<div class="status" id="positiveShopProbeStatus" style="white-space:pre-wrap"></div>
<div class="status" id="positiveStatus" style="white-space:pre-wrap"></div><div id="positiveList"></div></div></section>"""
s = s.replace('</main>', positive_html + '</main>', 1)
s = s.replace('data-target-view="ordercount"><span', 'data-target-view="ordercount"><span', 1)
positive_script = """<script>
async function probePositiveShopSwitch(button){
 const out=document.getElementById('positiveShopProbeStatus');
 button.disabled=true;out.textContent='⏳ Перевіряємо два магазини без публікації…';
 try{
  const res=await fetch('/api/positive/shop-switch-probe',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
  const data=await res.json();if(!res.ok||data.status!=='ok')throw Error(data.message||'Помилка перевірки');
  const lines=(data.shops||[]).map(x=>'Акаунт '+x.account_id+': sign-to HTTP '+String(x.switch_status)+', перехід у CMS '+(x.redirect_to_cms?'так':'ні')+', відгуки HTTP '+String(x.reviews_status)+', company_id '+(x.company_ids||[]).join(', ')+', відгуків на сторінці '+String(x.review_count)+(x.error?', помилка: '+x.error:''));
  out.textContent=lines.join('\\n')+'\\nРізні магазини підтверджені: '+(data.distinct_companies?'✅ так':'⚠️ ні')+'. Тест лише читання.';
 }catch(e){out.textContent='❌ '+e.message}
 finally{button.disabled=false}
}
const operationsStore=async(kind,method='GET',key='',value=null)=>{
 const opts={method,headers:{'Content-Type':'application/json'}};
 if(method==='POST')opts.body=JSON.stringify({key,value});
 const response=await fetch('/api/operations/store/'+kind,opts);
 const data=await response.json();
 if(!response.ok||data.status!=='ok')throw Error(data.message||'Спільне сховище недоступне');
 return data;
};
let positiveSharedJournal={},positiveSharedReady=false;
const positiveDraftKey=(day)=>'teh-positive-drafts-d1-'+day;
function positiveLocalDrafts(day){try{return JSON.parse(localStorage.getItem(positiveDraftKey(day))||'{}')}catch(e){return {}}}
function positiveStoreDraftLocal(day,key,text){const d=positiveLocalDrafts(day);d[key]=text;try{localStorage.setItem(positiveDraftKey(day),JSON.stringify(d))}catch(e){}}
async function positiveSaveD1Draft(day,key,text){
 positiveStoreDraftLocal(day,key,text);
 const res=await fetch('/positive/drafts',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({day,key,text})});
 const data=await res.json();
 if(!res.ok||data.status!=='ok')throw Error(data.message||'D1 недоступна');
}
async function positiveLoadD1Drafts(day){
 const local=positiveLocalDrafts(day);
 const res=await fetch('/positive/drafts?day='+encodeURIComponent(day),{cache:'no-store'});
 const data=await res.json();
 if(!res.ok||data.status!=='ok')throw Error(data.message||'D1 недоступна');
 const remote=Object.fromEntries(Object.entries(data.items||{}).map(([k,v])=>[k,v.text||'']));
 const merged={...remote,...local};
 try{localStorage.setItem(positiveDraftKey(day),JSON.stringify(merged))}catch(e){}
 for(const [key,text] of Object.entries(local))if(!(key in remote))positiveSaveD1Draft(day,key,text).catch(()=>{});
 return merged;
}

async function positiveLoadShared(){
 const [templates,journal]=await Promise.all([
   operationsStore('positive_templates'),operationsStore('positive_journal')
 ]);
 let local={};try{local=JSON.parse(localStorage.getItem('teh-positive-journal-v1')||'{}')}catch(e){}
 positiveSharedJournal=positiveFailureJournal({...((journal.items)||{}),...local});positiveSharedReady=true;
 positiveJournalWrite(positiveSharedJournal);
 const saved=templates.items?.default;
 if(Array.isArray(saved))document.getElementById('positiveTemplates').value=saved.join('\\n');
 positiveShowJournal();
}
async function positiveSaveSharedTemplates(){
 const el=document.getElementById('positiveTemplates');
 const list=el.value.split(/\\r?\\n/).map(x=>x.trim()).filter(Boolean);
 await operationsStore('positive_templates','POST','default',list);
}
async function positiveImportLocal(){
 try{
   const old=JSON.parse(localStorage.getItem('teh-positive-templates-v1')||'[]');
   if(!Array.isArray(old)||!old.length)return alert('У браузері немає шаблонів для перенесення.');
   if(!confirm('Перенести '+old.length+' шаблонів у спільне сховище?'))return;
   await operationsStore('positive_templates','POST','default',old);
   document.getElementById('positiveTemplates').value=old.join('\\n');
   alert('Шаблони перенесено.');
 }catch(e){alert('Не вдалося перенести: '+e.message)}
}
async function positiveManualUpdate(key,value){
 const res=await fetch('/api/operations/store/positive_journal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key,value,action:'manual_update'})});
 const data=await res.json();if(!res.ok||data.status!=='ok')throw Error(data.message||'Не вдалося записати статус');
}
async function positiveImportLocalJournal(){
 try{
   const old=JSON.parse(localStorage.getItem('teh-positive-journal-v1')||'{}');
   const entries=Object.entries(old);
   if(!entries.length)return alert('Локальний журнал порожній.');
   if(!confirm('Перенести '+entries.length+' записів пакетами? Уже перенесені записи буде пропущено.'))return;
   let done=0,skipped=0;
   for(let i=0;i<entries.length;i+=50){
     const chunk=entries.slice(i,i+50).map(([key,value])=>({key,value}));
     const response=await fetch('/api/operations/import-positive-journal',{
       method:'POST',headers:{'Content-Type':'application/json'},
       body:JSON.stringify({entries:chunk})
     });
     const result=await response.json();
     if(!response.ok||result.status!=='ok')throw Error(result.message||'Помилка Google Sheets');
     done+=result.inserted||0;skipped+=result.skipped||0;
   }
   await positiveLoadShared();
   alert('Готово! Додано '+done+' записів, пропущено вже наявних: '+skipped+'.');
 }catch(e){alert('Помилка перенесення: '+e.message+'\\nУже перенесені записи збережені. Спробуйте пізніше.')}
}
const positiveCachePrefix='teh-positive-v2:';
let positiveRunBusy=false;
function positiveCacheKey(day){return positiveCachePrefix+day}
function positiveRead(day){
 try{const v=JSON.parse(localStorage.getItem(positiveCacheKey(day))||'null');return v&&v.shops&&typeof v.shops==='object'?v:{shops:{},flags:[]}}catch(e){return {shops:{},flags:[]}}
}
function positiveSave(day,v){
 try{localStorage.setItem(positiveCacheKey(day),JSON.stringify(v))}
 catch(e){document.getElementById('positiveStatus').textContent+=' ⚠️ Не вдалося зберегти результат у браузері.'}
}
async function positiveSyncDay(day,state){
 for(const [id,shop] of Object.entries(state.shops||{})){
   const payload={...shop};
   const reviews=Array.isArray(payload.reviews)?payload.reviews:[];
   delete payload.reviews;
   const chunks=[];
   let part=[];
   for(const review of reviews){
     const candidate=[...part,review];
     if(JSON.stringify(candidate).length>25000&&part.length){chunks.push(part);part=[review]}
     else part=candidate;
   }
   if(part.length)chunks.push(part);
   await operationsStore('positive_cache','POST',day+':'+id+':meta',{...payload,chunk_count:chunks.length});
   for(let n=0;n<chunks.length;n++){
     await operationsStore('positive_cache','POST',day+':'+id+':'+n,chunks[n]);
   }
 }
}
async function positiveLoadSharedDay(){
 const day=document.getElementById('positiveDay').value;
 if(!day)return alert('Оберіть дату.');
 try{
   const data=await operationsStore('positive_cache');
   const items=data.items||{},state=positiveRead(day);
   let count=0;
   for(const [key,meta] of Object.entries(items)){
     if(!key.startsWith(day+':')||!key.endsWith(':meta'))continue;
     const id=key.slice(day.length+1,-5);
     if(state.shops[id]&&state.shops[id].complete&&!state.shops[id].error)continue;
     const chunks=[];
     for(let i=0;i<(meta.chunk_count||0);i++){
       const part=items[day+':'+id+':'+i];
       if(!Array.isArray(part))throw Error('Неповні дані магазину '+id);
       chunks.push(...part);
     }
     state.shops[id]={...meta,reviews:chunks};delete state.shops[id].chunk_count;count++;
   }
   localStorage.setItem(positiveCacheKey(day),JSON.stringify(state));
   positiveRender(day);
   alert('Завантажено результатів магазинів: '+count);
 }catch(e){alert('Не вдалося завантажити спільні результати: '+e.message)}
}
async function positiveImportLocalResults(){
 const day=document.getElementById('positiveDay').value;
 if(!day)return alert('Оберіть дату для перенесення.');
 const state=positiveRead(day);
 if(!Object.keys(state.shops||{}).length)return alert('За цю дату немає локальних результатів.');
 try{await positiveSyncDay(day,state);alert('Результати за '+day+' перенесено.')}
 catch(e){alert('Помилка: '+e.message+'; локальна копія збережена.')}
}
function positiveRender(day){
 const out=document.getElementById('positiveStatus'),list=document.getElementById('positiveList');
 const state=positiveRead(day), shops=Object.values(state.shops);
 const errors=shops.filter(x=>!x.complete||x.error), successful=shops.filter(x=>x.complete&&!x.error);
 const data={shops,reviews:successful.flatMap(x=>x.reviews||[]),pages_checked:shops.reduce((n,x)=>n+(x.pages_checked||0),0)};
 const seen=new Set();data.reviews=data.reviews.filter(x=>{const key=x.company_id+':'+x.id;if(seen.has(key))return false;seen.add(key);return true});
 const counts={unanswered:0,answered:0,needs_check:0};
 for(const x of data.reviews)counts[x.reply_status]=(counts[x.reply_status]||0)+1;
 out.textContent='За '+day+': успішно '+successful.length+'; не вдалося '+errors.length+'; позитивних відгуків '+data.reviews.length+'; без відповіді '+counts.unanswered+'; вже з коментарем '+counts.answered+'; сторінок '+data.pages_checked+'. '+(errors.length?'⚠️ Повторіть: '+errors.map(x=>x.shop_name).join(', ')+'.':'')+' Публікація вимкнена.';
 list.replaceChildren();
  const toolbar=document.createElement('div');toolbar.style.cssText='padding:14px 4px;font-weight:700;color:#334155';list.append(toolbar);
  const eligible=data.reviews.filter(r=>r.reply_status==='unanswered');
  // Display only reviews that still need replies; retain all collected reviews in cache and counts.
  const exclusions=new Set(state.flags||[]);
  const suspicious=/але|проте|однак|хоча|жах|поган|обман|шахра|хам|груб|брак|поламан|зламан|не рекоменд|не працю|не відповіда|повернен|розчар|скарг|проблем|дефект|хірн|фігн|твар|лайно|говн|ужас|плох|затрим|довго чека/iu;
  function update(){toolbar.textContent='До відповіді: '+(eligible.length-exclusions.size)+' · Виключено: '+exclusions.size+' · Публікація вимкнена';}
  for(const review of eligible){
   const row=document.createElement('article');row.style.cssText='display:flex;gap:16px;justify-content:space-between;align-items:flex-start;border:1px solid #e2e8f0;border-radius:14px;padding:18px;margin:10px 0;background:#fff';
   const main=document.createElement('div');main.style.cssText='min-width:0;flex:1';
   const title=document.createElement('div');title.style.cssText='font-size:13px;color:#64748b';
   const stars=document.createElement('span');stars.style.cssText='color:#8b5cf6;font-size:17px;letter-spacing:2px;margin-right:12px';stars.textContent='★'.repeat(review.rating);
   title.append(stars,document.createTextNode((review.shop_name||'Магазин')+' · № '+review.id+' · '+(review.date_raw||'Дата невідома').slice(0,10)));main.append(title);
   const body=document.createElement('p');body.style.cssText='font-size:15px;line-height:1.55;white-space:pre-wrap;overflow-wrap:anywhere;margin:12px 0 0';body.textContent=review.text||'Без тексту';main.append(body);
   if(review.reply_status==='unanswered'&&review.text&&suspicious.test(review.text)){
    row.style.borderColor='#fbbf24';row.style.background='#fffbeb';
    const warning=document.createElement('div');warning.style.cssText='color:#92400e;font-size:12px;font-weight:700;margin-top:10px';
    warning.textContent='⚠️ Перевірте зміст — можливе невдоволення';main.append(warning);
   }
   if(review.reply_status!=='unanswered'){
    row.style.background='#f8fafc';row.style.opacity='.7';
    const status=document.createElement('div');status.style.cssText='font-size:12px;color:#64748b;margin-top:9px';
    status.textContent=review.reply_status==='answered'?'Вже є коментар — пропущено':'Статус невизначений — пропущено';main.append(status);
   }
   row.append(main);
   if(review.reply_status==='unanswered'){
    const label=document.createElement('label');label.title='Виключити з автоматичних відповідей';
    label.style.cssText='position:relative;display:flex;align-items:center;justify-content:center;cursor:pointer;flex-shrink:0;width:46px;height:46px;border-radius:12px;background:#f1f5f9;border:1px solid #e2e8f0';
    const check=document.createElement('input');check.type='checkbox';check.setAttribute('aria-label','Виключити відгук № '+review.id);
    check.style.cssText='position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer';
    const emoji=document.createElement('span');emoji.textContent='🚩';emoji.style.cssText='font-size:23px;filter:grayscale(1);opacity:.55;pointer-events:none';
    if(exclusions.has(review.company_id+':'+review.id)){check.checked=true;label.classList.add('is-excluded');row.style.background='#fff1f2';row.style.borderColor='#fda4af';label.style.background='#ffe4e6';emoji.style.filter='none';emoji.style.opacity='1'}
    check.addEventListener('change',()=>{label.classList.toggle('is-excluded',check.checked);if(check.checked){exclusions.add(review.company_id+':'+review.id);row.style.background='#fff1f2';row.style.borderColor='#fda4af';label.style.background='#ffe4e6';emoji.style.filter='none';emoji.style.opacity='1';}else{exclusions.delete(review.company_id+':'+review.id);row.style.background=suspicious.test(review.text||'')?'#fffbeb':'#fff';row.style.borderColor=suspicious.test(review.text||'')?'#fbbf24':'#e2e8f0';label.style.background='#f1f5f9';emoji.style.filter='grayscale(1)';emoji.style.opacity='.55';}state.flags=[...exclusions];positiveSave(day,state);update()});
    label.append(check,emoji);row.append(label);
   }
   list.append(row);
  }
  update();
  const note=document.createElement('p');note.style.cssText='font-size:12px;color:#64748b;margin-top:14px';note.textContent='🚩 — виключити відгук. Позначки зберігаються у цьому браузері для вибраної дати. Відправлення відповідей вимкнено.';list.append(note);
}
async function positiveFetchShop(day,offset,companyId,skipIds){
 const body=companyId?{date:day,offset:0,company_id:companyId}:{date:day,offset,skip_company_ids:skipIds||[]};
 let lastError;
 for(let attempt=1;attempt<=3;attempt++){
  try{
   const res=await fetch('/api/positive/shops-batch',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),cache:'no-store'});
   if(!(res.headers.get('content-type')||'').includes('application/json'))throw Error('Сервер повернув HTML (HTTP '+res.status+')');
   const batch=await res.json();
   if(!res.ok||batch.status!=='ok')throw Error(batch.message||'Помилка збору (HTTP '+res.status+')');
   return batch;
  }catch(e){
   lastError=e;
   if(attempt<3){
    const status=document.getElementById('positiveStatus');
    if(status)status.textContent='⏳ Тимчасова помилка магазину №'+(offset+1)+': '+e.message+'. Повтор '+attempt+'/2…';
    await new Promise(resolve=>setTimeout(resolve,attempt*1500));
   }
  }
 }
 throw Error('Не вдалося отримати магазин №'+(offset+1)+' після 3 спроб: '+lastError.message);
}
async function loadPositivePreview(button,retryOnly=false){
 const day=document.getElementById('positiveDay').value,out=document.getElementById('positiveStatus');
 if(!day){out.textContent='❌ Оберіть дату.';return}
 if(positiveRunBusy)return;
 positiveRunBusy=true;
 const controls=document.querySelectorAll('#positive-reviews button.run');controls.forEach(b=>b.disabled=true);
 let state=positiveRead(day),expectedTotal=null,collectionError=null;
 try{
  if(retryOnly){
   const failed=Object.values(state.shops).filter(x=>!x.complete||x.error);
   if(!failed.length){positiveRender(day);return}
   for(let i=0;i<failed.length;i++){
    const shop=failed[i];
    out.textContent='⏳ Повтор '+(i+1)+'/'+failed.length+': '+shop.shop_name;
    try{
     const batch=await positiveFetchShop(day,0,shop.company_id);
     const result=batch.shops[0];
     if(result&&String(result.company_id)===String(shop.company_id)){state.shops[shop.company_id]=result;positiveSave(day,state)}
    }catch(e){state.shops[shop.company_id]={...shop,complete:false,error:e.message};positiveSave(day,state)}
    positiveRender(day);
   }
  }else{
   let offset=0,total=1;
   while(offset<total){
    out.textContent='⏳ Магазин '+(offset+1)+'/'+(total===1?'…':total)+'; успішні результати збережено';
    const skipIds=Object.values(state.shops).filter(x=>x.complete&&!x.error).map(x=>x.company_id);
    let batch;
    try{batch=await positiveFetchShop(day,offset,null,skipIds)}
    catch(e){
     collectionError=e;
     out.textContent='⚠️ Магазин №'+(offset+1)+' не відповів після повторів: '+e.message+'. Перевіряємо наступні.';
     offset++;
     continue;
    }
    total=batch.total_shops;expectedTotal=total;
    if(!batch.shops.length)throw Error('Порожня відповідь магазину');
    for(const shop of batch.shops){
     if(shop.skipped_cached)continue;
     const previous=state.shops[shop.company_id];
     if(!previous||!previous.complete||previous.error||shop.complete&&!shop.error){
      state.shops[shop.company_id]=shop;
     }
    }
    positiveSave(day,state);
    offset=batch.next_offset;
   }
  }
 }catch(e){collectionError=e;out.textContent='❌ '+e.message+'; попередні результати збережені.'}
 finally{positiveRunBusy=false;controls.forEach(b=>b.disabled=false);positiveRender(day);if(expectedTotal!==null){const checked=Object.keys(positiveRead(day).shops||{}).length;if(checked<expectedTotal)out.textContent+=' ⚠️ Перевірено '+checked+' із '+expectedTotal+' активних магазинів. Збір перервано; збережені магазини не втрачено.';else out.textContent+=' Перевірено магазинів: '+checked+' із '+expectedTotal+'.'}
 if(!collectionError){positiveSyncDay(day,state).catch(e=>{const el=document.getElementById('positiveStatus');if(el)el.textContent+=' ⚠️ Спільне сховище: '+e.message+' (локальна копія збережена).';});}
 }
}
async function refreshPositivePreview(button){
 const day=document.getElementById('positiveDay').value;
 if(!day){document.getElementById('positiveStatus').textContent='❌ Оберіть дату.';return}
 if(positiveRunBusy)return;
 // Keep exclusion flags and the separate publication journal. Only invalidate
 // cached read-only shop snapshots so Prom is queried again for this date.
 const state=positiveRead(day);
 state.shops={};
 positiveSave(day,state);
 await loadPositivePreview(button,false);
}
function retryPositiveFailed(button){loadPositivePreview(button,true)}
let positiveQueueStop=false;
let positiveQueueRunning=false;
let positiveDraftPlan=[];
function positiveJournalKey(){return 'teh-positive-journal-v1'}
function positiveMayPublish(key,journal){
 const entry=journal[key];
 return !entry||entry.status==='manually_absent'||entry.status==='preflight_failed';
}
function positiveFailureJournal(journal){
 return Object.fromEntries(Object.entries(journal||{}).filter(([key,item])=>item&&
  !['verified','manually_verified','sent','success'].includes(item.status)));
}
function positiveJournalRead(){return positiveSharedJournal}
function positiveToggleJournal(button){
 const target=document.getElementById('positiveJournalView');
 const opening=target.style.display==='none';
 target.style.display=opening?'block':'none';
 button.textContent=opening?'📋 Сховати журнал спроб':'📋 Показати журнал спроб';
 button.setAttribute('aria-expanded',String(opening));
 if(opening)positiveShowJournal();
}
function positiveShowJournal(){
 const target=document.getElementById('positiveJournalView');target.replaceChildren();
 const journal=positiveJournalRead(),entries=Object.entries(positiveFailureJournal(journal)).sort((a,b)=>String(a[1].at||'').localeCompare(String(b[1].at||'')));
 if(!entries.length){target.textContent='Журнал поки порожній.';return}
 const intro=document.createElement('p');intro.style.cssText='font-size:13px;color:#475569;margin:8px 0';
 intro.textContent='Перевіряйте кожен відгук у зазначеному магазині. Номер нижче — ID відгуку, а не замовлення. Ручне підтвердження не надсилає нічого в Prom.';
 target.append(intro);
 for(const [key,item] of entries){
  const parts=key.split(':'),company=parts[0],opinion=parts[1]||key;
  const card=document.createElement('div');card.style.cssText='border:1px solid #cbd5e1;border-radius:10px;padding:12px;margin:8px 0;background:#fff';
  const name=document.createElement('div');name.style.cssText='font-weight:800;font-size:16px;color:#172554';
  name.textContent='🏪 '+(item.shop||'Магазин '+company);
  const id=document.createElement('div');id.style.cssText='font-size:14px;font-weight:700;margin-top:4px';
  id.textContent='ID відгуку №'+opinion+' · company_id '+company;
  const stamp=document.createElement('div');stamp.style.cssText='font-size:12px;color:#64748b;margin-top:4px';
  stamp.textContent='Спроба: '+(item.at?new Date(item.at).toLocaleString('uk-UA'):'невідомо');
  const state=document.createElement('div');state.style.cssText='font-size:13px;margin-top:6px;font-weight:700';
  const statusLabel=()=>item.status==='manually_verified'?'✅ Підтверджено вручну в Prom':item.status==='sent'?'🟡 API підтвердив; у Prom не перевірено':item.status==='attempted'?'⚠️ Невизначено — перевірити в Prom':item.status==='manually_absent'?'❌ Перевірено — відповіді немає':item.status==='verified'?'✅ Перевірено сервером у Prom':'⚠️ '+(item.status||'Невідомо');
  state.textContent=statusLabel();
  const reply=document.createElement('div');reply.style.cssText='font-size:12px;margin-top:6px;white-space:pre-wrap;color:#475569';
  reply.textContent='Текст спроби: '+(item.comment||'не збережено');
  card.append(name,id,stamp,state,reply);
  if(item.status!=='manually_verified'){
   const verify=document.createElement('button');verify.type='button';verify.className='run';
   verify.style.cssText='background:#64748b;margin-top:8px';
   verify.textContent='✅ Я перевірила коментар у Prom';
   verify.addEventListener('click',async()=>{
    if(!confirm('Підтверджуєте, що саме цей текст опублікований у магазині '+(item.shop||company)+' під відгуком №'+opinion+'?'))return;
    const latest=positiveJournalRead();
    if(!latest[key])return;
    latest[key]={...latest[key],status:'manually_verified',verified_at:new Date().toISOString()};
    if(!positiveJournalWrite(latest)){alert('Не вдалося зберегти підтвердження.');return}
    positiveShowJournal();
   });
   card.append(verify);
  }
  if(item.status!=='manually_absent'&&item.status!=='manually_verified'){
   const absent=document.createElement('button');absent.type='button';absent.className='run';
   absent.style.cssText='background:#9f1239;margin-top:8px;margin-left:6px';
   absent.textContent='❌ Перевірила — відповіді немає';
   absent.addEventListener('click',async()=>{
    if(!confirm('Ви перевірили саме магазин '+(item.shop||company)+' та відгук №'+opinion+' і відповіді там немає? Це лише запис у журналі, нічого не надсилається.'))return;
    const latest=positiveJournalRead();
    if(!latest[key])return;
    latest[key]={...latest[key],status:'manually_absent',checked_at:new Date().toISOString()};
    if(!positiveJournalWrite(latest)){alert('Не вдалося зберегти результат перевірки.');return}
    positiveShowJournal();
   });
   card.append(absent);
  }
  target.append(card);
 }
}
function positiveExportJournal(){
 const blob=new Blob([JSON.stringify(positiveJournalRead(),null,2)],{type:'application/json'});
 const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='positive-reply-journal.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function positiveJournalWrite(journal){
 try{const failed=positiveFailureJournal(journal);localStorage.setItem(positiveJournalKey(),JSON.stringify(failed));positiveSharedJournal=failed;return true}
 catch(e){return false}
}
function positiveStopQueue(){positiveQueueStop=true;const el=document.getElementById('positiveQueueStatus');if(el)el.textContent='⏹ Зупинка запитана. Поточний запит буде завершено.'}
async function positiveParsePublishResponse(res,startedAt){
 const type=(res.headers.get('content-type')||'').toLowerCase();
 const duration=Math.round(performance.now()-startedAt);
 const ray=res.headers.get('cf-ray')||'—';
 const requestId=res.headers.get('x-request-id')||'—';
 const diagnostic='HTTP '+res.status+' '+(res.statusText||'')+', тип '+(type||'не вказано')+', '+duration+' мс, CF-Ray '+ray+', Request-ID '+requestId;
 if(!type.includes('application/json')){
  // Never display response HTML: proxy error pages can contain sensitive details.
  throw Error('Неочікувана відповідь сервера ('+diagnostic+'). Результат публікації невідомий');
 }
 let result;
 try{result=await res.json()}catch(_){throw Error('Пошкоджений JSON ('+diagnostic+'). Результат публікації невідомий')}
 if(!res.ok||result.status!=='ok'||result.verified!==true){
  const error=Error((result.message||'Prom не підтвердив точний текст відповіді')+' ('+diagnostic+')');
  error.safePreflight=(result.stage==='preflight_read'&&result.post_attempted===false&&result.safe_to_retry===true);
  throw error;
 }
 return result;
}
async function positiveStartQueue(){
 const out=document.getElementById('positiveQueueStatus'),day=document.getElementById('positiveDay').value;
 if(positiveQueueRunning||positiveRunBusy){out.textContent='Інший процес уже виконується.';return}
 const limitChoice=document.getElementById('positiveBatchLimit').value;
 const limit=limitChoice==='all'?Infinity:Number(limitChoice);
 if(!(limitChoice==='all'||[10,25,50].includes(limit))){out.textContent='Оберіть кількість відповідей.';return}
 const state=positiveRead(day),flags=new Set(state.flags||[]),journal=positiveJournalRead();
 const shops=Object.values(state.shops);
 if(!shops.length||shops.some(x=>!x.complete||x.error)){out.textContent='Спершу завершіть збір усіх магазинів.';return}
 const candidates=positiveDraftPlan.filter(x=>{
  const key=x.company_id+':'+x.id,shop=state.shops[x.company_id];
  const fresh=shop&&(shop.reviews||[]).find(r=>String(r.id)===String(x.id));
  return fresh&&fresh.reply_status==='unanswered'&&!flags.has(key)&&positiveMayPublish(key,journal);
 }).slice(0,limit);
 if(!candidates.length){out.textContent='Немає доступних чернеток для запуску. Перевірте журнал та сформуйте план.';return}
 const names=candidates.slice(0,12).map(x=>x.shop_name+' №'+x.id).join('\\n')+(candidates.length>12?'\\n…та ще '+(candidates.length-12)+' відгуків':'');
 const confirmation=prompt('СПРАВЖНЯ ПУБЛІКАЦІЯ В PROM.\\nБуде надіслано до '+candidates.length+' відповідей:\\n'+names+'\\n\\nДля запуску введіть НАДІСЛАТИ '+candidates.length);
 if(confirmation!=='НАДІСЛАТИ '+candidates.length)return;
 positiveQueueStop=false;positiveQueueRunning=true;positiveRunBusy=true;
 let sent=0,failed=0,preflightFailed=0,processed=0;
 const failedKeys=[];
 const progress=()=> 'Оброблено '+processed+'/'+candidates.length+' · успішно '+sent+' · невдало '+failed+'.';
 try{
  for(const item of candidates){
   if(positiveQueueStop)break;
   const key=item.company_id+':'+item.id,now=positiveRead(day);
   const shop=now.shops[item.company_id],review=shop&&(shop.reviews||[]).find(r=>String(r.id)===String(item.id));
   if(!shop||!shop.complete||shop.error||!review||review.reply_status!=='unanswered'||(now.flags||[]).includes(key)){
    // Never publish a stale or ambiguous candidate; keep processing other reviews.
    failed++;processed++;failedKeys.push(key+' — статус відгуку змінився');
    out.textContent='⚠️ Пропущено '+key+'. '+progress();
    continue;
   }
   if(!positiveMayPublish(key,positiveJournalRead())){
    failed++;processed++;failedKeys.push(key+' — попередня невизначена спроба');
    out.textContent='⚠️ Пропущено '+key+'. '+progress();
    continue;
   }
   const currentJournal=positiveJournalRead();
   const isRetry=currentJournal[key]?.status==='manually_absent';
   currentJournal[key]={status:'attempted',day,shop:item.shop_name,comment:item.comment,at:new Date().toISOString(),previous_attempt:currentJournal[key]||null};
   if(!positiveJournalWrite(currentJournal)){
    out.textContent='⛔ Неможливо записати журнал. Публікацію припинено для безпеки. '+progress();
    break;
   }
   out.textContent='⏳ Надсилаємо '+key+' ('+(processed+1)+'/'+candidates.length+'). '+progress();
   let rateLimited=false;
   try{
    const startedAt=performance.now();
    const res=await fetch('/api/positive/publish-one',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({company_id:item.company_id,opinion_id:item.id,comment:item.comment,retry_verified_absent:isRetry,retry_confirmation:isRetry?'ПЕРЕВІРЕНО НЕМАЄ':null,confirmation:'НАДІСЛАТИ'})});
    rateLimited=res.status===429;
    await positiveParsePublishResponse(res,startedAt);
    const done=positiveJournalRead();delete done[key];
    if(!positiveJournalWrite(done)){out.textContent='⛔ Не вдалося оновити журнал після успішної публікації. Чергу зупинено для безпеки.';break}
    review.reply_status='answered';positiveSave(day,now);sent++;
    out.textContent='✅ '+progress();
   }catch(e){
    failed++;failedKeys.push(key+' — '+String(e.message||e));
    if(e.safePreflight){
     const saved=positiveJournalRead();
     if(saved[key]?.status==='attempted'){
      saved[key]={...saved[key],status:'preflight_failed',error:String(e.message),failed_at:new Date().toISOString()};
      if(!positiveJournalWrite(saved)){out.textContent='⛔ Помилка збереження журналу. Чергу зупинено для безпеки.';break}
     }
     preflightFailed++;
    }
    // Uncertain POSTs remain "attempted" and are not eligible for automatic retry.
    out.textContent='⚠️ Помилка '+key+'. '+progress()+' Запис у журналі; продовжуємо.';
   }
   processed++;
   if(!positiveQueueStop&&processed<candidates.length){
    if(rateLimited){
     out.textContent='⏳ Prom обмежив запити (HTTP 429). Захисна пауза 60 секунд. '+progress();
     await new Promise(resolve=>setTimeout(resolve,60000));
    }else{
     await new Promise(resolve=>setTimeout(resolve,2000));
    }
   }
  }
 }finally{
  positiveQueueRunning=false;positiveRunBusy=false;positiveRender(day);
  out.textContent=(positiveQueueStop?'⏹ Зупинено на прохання. ':'🏁 Черга завершена. ')+progress()+
   (preflightFailed?' · без POST (підтверджено сервером): '+preflightFailed+'.':'')+
   (failedKeys.length?' Невдалі: '+failedKeys.slice(0,12).join('; ')+(failedKeys.length>12?'; ще '+(failedKeys.length-12):'')+'.':'')+
   ' Перевірте журнал спроб; невизначені публікації автоматично не повторюються.';
 }
}
async function positiveBuildDrafts(button){
 const day=document.getElementById('positiveDay').value, status=document.getElementById('positiveDraftStatus');
 const target=document.getElementById('positiveDraftList');target.replaceChildren();
 if(!day){status.textContent='❌ Спочатку виберіть дату.';return}
 const templates=document.getElementById('positiveTemplates').value.split(/\\r?\\n/).map(x=>x.trim()).filter(Boolean);
 if(!templates.length){status.textContent='❌ Додайте хоча б один шаблон відповіді.';return}
 try{await positiveSaveSharedTemplates()}catch(e){status.textContent='❌ Шаблони не збережені у спільному сховищі: '+e.message;return}
 const state=positiveRead(day), shops=Object.values(state.shops);
 const failed=shops.filter(x=>!x.complete||x.error);
 if(!shops.length){status.textContent='❌ Спочатку зберіть відгуки.';return}
 if(failed.length){status.textContent='⚠️ Спершу повторіть невдалі магазини: '+failed.map(x=>x.shop_name).join(', ');return}
 const flags=new Set(state.flags||[]),journal=positiveJournalRead();
 const seen=new Set(),eligible=[];
 for(const shop of shops){
  for(const review of shop.reviews||[]){
   const key=String(review.company_id)+':'+String(review.id);
   if(seen.has(key))continue;seen.add(key);
   if(review.reply_status!=='unanswered'||flags.has(key)||!positiveMayPublish(key,journal))continue;
   eligible.push(review);
  }
 }
 eligible.sort((a,b)=>String(a.company_id).localeCompare(String(b.company_id))||String(a.id).localeCompare(String(b.id),undefined,{numeric:true}));
 status.textContent='🧪 Підготовлено '+eligible.length+' чернеток за '+day+' із '+templates.length+' шаблонів. Успішні та невизначені спроби виключені; перевірені без відповіді доступні для повторної спроби. Перед публікацією сервер перевіряє актуальний стан у Prom.';
 const savedDrafts=positiveLocalDrafts(day);
 positiveDraftPlan=eligible.map((review,i)=>({...review,comment:savedDrafts[String(review.company_id)+':'+String(review.id)]??templates[i%templates.length]}));
 // Restore cross-device drafts from D1 without blocking plan preparation.
 try{
  const remote=await positiveLoadD1Drafts(day);
  positiveDraftPlan.forEach(item=>{const key=String(item.company_id)+':'+String(item.id);if(key in remote)item.comment=remote[key]});
 }catch(e){status.textContent+=' ℹ️ D1 недоступна, використовуються локальні чернетки.'}
 // New plans are saved locally immediately and synchronized to D1 in the background.
 for(const item of positiveDraftPlan){
  const key=String(item.company_id)+':'+String(item.id);
  positiveStoreDraftLocal(day,key,item.comment);
  // Save only newly created drafts; existing D1 records were loaded above.
  if(!(key in savedDrafts))positiveSaveD1Draft(day,key,item.comment).catch(()=>{});
 }
 const fragment=document.createDocumentFragment();
 for(let i=0;i<eligible.length;i++){
  const review=eligible[i],wrap=document.createElement('div');
  wrap.style.cssText='padding:12px;margin:8px 0;border:1px solid #e2e8f0;border-radius:10px;background:#fafaff';
  const heading=document.createElement('div');heading.style.cssText='font-size:12px;color:#64748b;font-weight:700';
  heading.textContent=review.shop_name+' · № '+review.id+' · Шаблон '+(i%templates.length+1);
  const buyer=document.createElement('p');buyer.textContent='Покупець: '+(review.text||'Без тексту');buyer.style.cssText='font-size:13px';
  const reply=document.createElement('textarea');reply.value=positiveDraftPlan[i].comment;reply.rows=3;reply.style.cssText='display:block;width:100%;box-sizing:border-box;font-size:14px;padding:8px;margin:8px 0;border:1px solid #cbd5e1;border-radius:8px';
  let saveTimer;reply.addEventListener('input',()=>{
   positiveDraftPlan[i].comment=reply.value;
   const key=String(review.company_id)+':'+String(review.id);
   positiveStoreDraftLocal(day,key,reply.value);
   clearTimeout(saveTimer);saveTimer=setTimeout(()=>positiveSaveD1Draft(day,key,reply.value).catch(()=>{}),900);
  });
  const send=document.createElement('button');send.type='button';send.className='run';
  send.style.cssText='background:#b45309;margin-top:6px';
  send.textContent='🧪 Надіслати лише цю відповідь';
  send.addEventListener('click',async()=>{
   if(positiveRunBusy)return;
   if(!positiveMayPublish(String(review.company_id)+':'+String(review.id),positiveJournalRead())){alert('Відгук уже має спробу. Повтор дозволений лише зі статусом «Перевірено — відповіді немає».');return}
   const fresh=positiveRead(day),stored=fresh.shops[String(review.company_id)];
   const current=stored&&(stored.reviews||[]).find(x=>String(x.id)===String(review.id));
   if(!stored||!stored.complete||stored.error||!current||current.reply_status!=='unanswered'||(fresh.flags||[]).includes(String(review.company_id)+':'+String(review.id))){
    alert('Відгук уже виключено або його статус змінився. Публікацію скасовано.');return;
   }
   const message=positiveDraftPlan[i].comment;
   const confirmation=prompt('УВАГА: це СПРАВЖНЯ публікація в Prom.\\nМагазин: '+review.shop_name+'\\nВідгук: №'+review.id+'\\nТекст: '+message+'\\n\\nДля надсилання рівно ОДНІЄЇ відповіді введіть НАДІСЛАТИ');
   if(confirmation!=='НАДІСЛАТИ')return;
   const key=String(review.company_id)+':'+String(review.id);
   const journal=positiveJournalRead();
   if(!positiveMayPublish(key,journal)){alert('Відгук уже має спробу. Перевірте статус у журналі.');return}
   const isRetry=journal[key]?.status==='manually_absent';
   journal[key]={status:'attempted',day,shop:review.shop_name,comment:message,at:new Date().toISOString(),previous_attempt:journal[key]||null};
   if(!positiveJournalWrite(journal)){alert('Не вдалося зберегти журнал. Відправлення скасовано.');return}
   positiveRunBusy=true;send.disabled=true;
   const status=document.getElementById('positiveDraftStatus');
   status.textContent='⏳ Надсилаємо одну відповідь і перевіряємо її в Prom…';
   try{
    const startedAt=performance.now();
    const res=await fetch('/api/positive/publish-one',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
     company_id:String(review.company_id),opinion_id:String(review.id),comment:message,retry_verified_absent:isRetry,retry_confirmation:isRetry?'ПЕРЕВІРЕНО НЕМАЄ':null,confirmation
    })});
    const result=await positiveParsePublishResponse(res,startedAt);
    const updated=positiveJournalRead();
    delete updated[key];positiveJournalWrite(updated);
    current.reply_status='answered';positiveSave(day,fresh);
    send.textContent='✅ Перевірено в Prom';send.disabled=true;
    status.textContent='✅ Відповідь №'+review.id+' підтверджено повторним читанням Prom.';
    positiveRender(day);
   }catch(e){
    status.textContent='⚠️ '+e.message+' Спроба записана в журналі як невизначена. Не надсилайте повторно без ручної перевірки в Prom.';
    send.disabled=true;send.textContent='⚠️ Перевірте журнал';
   }
   finally{positiveRunBusy=false}
  });
  wrap.append(heading,buyer,reply,send);fragment.append(wrap);
 }
 target.append(fragment);
}
async function positiveRestoreTemplates(){
 try{const templates=JSON.parse(localStorage.getItem('teh-positive-templates-v1')||'[]');const el=document.getElementById('positiveTemplates');if(el&&Array.isArray(templates))el.value=templates.join('\\n')}catch(e){}
 try{await positiveLoadShared()}catch(e){positiveSharedReady=false;try{positiveSharedJournal=positiveFailureJournal(JSON.parse(localStorage.getItem(positiveJournalKey())||'{}'))}catch(_){};positiveShowJournal()}
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',positiveRestoreTemplates);
else positiveRestoreTemplates();


</script>"""
s = s.replace('</body>', positive_script + '</body>', 1)

# Independent recovery runs even when the main positive-reviews script fails.
# Never overwrite or remove stored templates, review data, or attempt journal.
positive_recovery_script = """<script>
(function(){
 function restorePositiveSavedData(){
  const dayInput=document.getElementById('positiveDay');
  const templatesInput=document.getElementById('positiveTemplates');
  if(!dayInput||!templatesInput)return;
  try{
   const raw=localStorage.getItem('teh-positive-templates-v1');
   if(raw&&!templatesInput.value){
    const templates=JSON.parse(raw);
    if(Array.isArray(templates))templatesInput.value=templates.join('\\n');
   }
  }catch(e){}
  try{
   const dates=[];
   for(let i=0;i<localStorage.length;i++){
    const key=localStorage.key(i)||'';
    const match=/^teh-positive-v2:(\\d{4}-\\d{2}-\\d{2})$/.exec(key);
    if(match)dates.push(match[1]);
   }
   dates.sort();
   if(!dayInput.value&&dates.length)dayInput.value=dates[dates.length-1];
   if(dayInput.value&&typeof positiveRender==='function'){
    positiveRender(dayInput.value);
   }else if(dayInput.value){
    const status=document.getElementById('positiveStatus');
    if(status)status.textContent='⚠️ Збережені відгуки знайдено, але інтерфейс не завантажився. Не очищуйте дані браузера.';
   }
  }catch(e){
   const status=document.getElementById('positiveStatus');
   if(status)status.textContent='⚠️ Не вдалося відобразити збережені відгуки: '+String(e.message||e);
  }
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',restorePositiveSavedData);
 else restorePositiveSavedData();
})();
</script>"""
s = s.replace('</body>', positive_recovery_script + '</body>', 1)

# Database navigation: correspondence scripts, call scripts and refusal handling.
s = s.replace('data-view="scripts">💬 Скрипти</div>', 'data-view="scripts">💬 Скрипти для переписок</div><div class="sub" data-view="call-scripts">☎️ Скрипти для дзвінка</div><div class="sub" data-view="refusal-work">🚫 Робота з відмовою</div>', 1)
# Training materials subsections.
s = s.replace('data-view="training">📖 Навчальні матеріали</div>', 'data-view="training">📖 Навчальні матеріали</div><div class="sub training-child" data-view="boxes">↳ 📦 Коробки</div><div class="sub training-child" data-view="order-rules">↳ 🔄 Скасування та об’єднання замовлень</div><div class="sub training-child" data-view="call-training">↳ 📞 Стажування на продзвін</div><div class="sub training-child" data-view="operations-training">↳ 👥 Стажування на операційного менеджера</div>', 1)

# Restore the rich correspondence Scripts view deterministically.
start = s.index('<section class="view" id="scripts">')
end = s.index('</section>', start) + len('</section>')
scripts_section = '''<section class="view" id="scripts">
<div class="pagehead"><div class="pageicon">💬</div><div><h2>Скрипти для переписок</h2><p>Готові шаблони для спілкування з клієнтом у переписці.</p></div></div>
<div class="script-search-wrap"><input id="scriptSearch" class="faq-search" placeholder="Пошук по назві або тексту скрипта..."><span class="script-total">Усього: <b id="scriptTotal">0</b></span></div>
<div class="scripts-layout"><aside class="scripts-folders"><h3>Розділи</h3><div id="scriptFolders"></div></aside><div class="scripts-content"><div class="scripts-content-head"><h3 id="scriptCategoryTitle">Скрипти</h3><p id="scriptCategoryMeta"></p></div><div id="scriptCards"></div></div></div>
</section>'''
s = s[:start] + scripts_section + s[end:]

call_section = '''<section class="view" id="call-scripts">
<div class="pagehead"><div class="pageicon">☎️</div><div><h2>Скрипти для дзвінка</h2><p>Структура розмови з клієнтом під час телефонного дзвінка.</p></div></div>
<div class="script-search-wrap"><input id="callScriptSearch" class="faq-search" placeholder="Пошук по скрипту, товару, артикулу або фразі..."><span class="script-total">Знайдено блоків: <b id="callScriptTotal">0</b></span></div>
<div id="callScriptList"></div>
</section>'''
refusal_section = '''<section class="view" id="refusal-work">
<div class="pagehead"><div class="pageicon">🚫</div><div><h2>Робота з відмовою</h2><p>Структура опрацювання відмов клієнтів, причини та готові формулювання.</p></div></div>
<div id="refusalContent"></div>
</section>'''
boxes_section = '''<section class="view" id="boxes">
<div class="pagehead"><div class="pageicon">📦</div><div><h2>Навчальні матеріали — Коробки</h2><p>Інтерактивна інструкція з підбору коробки, габаритів та пакування.</p></div></div>
<div id="boxesApp"></div>
</section>'''
order_rules_section = '''<section class="view" id="order-rules">
<div class="pagehead"><div class="pageicon">🔄</div><div><h2>Скасування та об’єднання замовлень</h2><p>Правила роботи з кількома невідправленими замовленнями одного клієнта.</p></div></div>
<div id="orderRulesApp"></div>
</section>'''
call_training_section = '''<section class="view" id="call-training">
<div class="pagehead"><div class="pageicon">📞</div><div><h2>Стажування на продзвін</h2><p>Покрокова програма для нових менеджерів: Відгуки, КТВ, Бурундуки + Розетка.</p></div></div>
<div id="callTrainingApp"></div>
</section>'''
quick_requests_section = '''<section class="view" id="quick-requests"><div class="pagehead"><div class="pageicon">🐿️</div><div><h2>Швидка подача запитів</h2><p>Бурундуки та зміни з ТТН — прямо на сайті.</p></div></div><div id="quickRequestsApp"></div></section>'''
task_board_section = '''<section class="view" id="task-board">
<div class="pagehead"><div class="pageicon">📋</div><div><h2>Дошка задач</h2><p>Спільні задачі менеджерів, дедлайни та архів виконаного.</p></div></div>
<div id="taskBoardApp"></div>
</section>'''
operations_training_section = '''<section class="view" id="operations-training">
<div class="pagehead"><div class="pageicon">👥</div><div><h2>Стажування на операційного менеджера</h2><p>Щоденні та інтервальні завдання за навчальною програмою.</p></div></div>
<div id="operationsTrainingApp"></div>
</section>'''
s = s.replace('</main>', task_board_section + call_training_section + operations_training_section + quick_requests_section + '</main>', 1)

# Rich training materials editor lives inside the existing training view.
s = s.replace('<div class="empty"><h2>Навчальні матеріали</h2></div>', '<div id="trainingMaterialsApp"></div>', 1)

insert_at = s.index('</section>', s.index('<section class="view" id="scripts">')) + len('</section>')
s = s[:insert_at] + call_section + refusal_section + boxes_section + order_rules_section + s[insert_at:]

home_css = """<style>
#home{max-width:1220px}.home-welcome{display:flex;align-items:center;gap:18px;background:linear-gradient(115deg,#e8f1ff,#f8fbff);border:1px solid #d5e4fa;border-radius:18px;padding:24px 28px;margin-bottom:28px}.home-welcome-icon{display:grid;place-items:center;flex:0 0 56px;height:56px;border-radius:15px;background:#fff;font-size:28px}.home-welcome h3{margin:0 0 6px;font-size:22px;color:#173253}.home-welcome p{margin:0;color:#637b9c;line-height:1.5}.home-quick-group{margin:0 0 29px}.home-group-heading{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 14px}.home-group-heading h3{margin:0;font-size:20px;color:#193456}.home-group-heading p{margin:0;color:#7185a0;font-size:13px}.home-quick-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.home-shortcut{display:flex;flex-direction:column;align-items:flex-start;gap:9px;text-align:left;min-height:150px;padding:20px;border:1px solid #dce6f3;background:#fff;border-radius:16px;cursor:pointer;color:#1b3454;font:inherit;box-shadow:0 6px 20px #17385e09;transition:border-color .15s,transform .15s,box-shadow .15s}.home-shortcut:hover,.home-shortcut:focus-visible{border-color:#1769f6;transform:translateY(-2px);box-shadow:0 10px 24px #1769f61a;outline:none}.home-shortcut-icon{display:grid;place-items:center;background:#eef4ff;border-radius:12px;width:43px;height:43px;font-size:23px}.home-shortcut strong{font-size:16px}.home-shortcut small{color:#637b9c;font-size:13px;line-height:1.5}@media(max-width:1050px){.home-quick-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.home-quick-grid{grid-template-columns:1fr}.home-welcome{padding:18px}.home-group-heading{display:block}.home-group-heading p{margin-top:5px}}
</style>"""
s = s.replace('</head>', home_css + '</head>', 1)
operations_training_css = "<style>\n#operationsTrainingApp{max-width:1100px}.ot-intro{display:flex;gap:15px;align-items:center;background:#fff;border:1px solid #dce5f4;border-radius:16px;padding:20px;margin:0 0 16px}.ot-intro h3{margin:0 0 5px;color:#172f50;font-size:19px}.ot-intro p{margin:0;color:#657b98;line-height:1.5}.ot-icon{font-size:27px;background:#e9f2ff;padding:12px;border-radius:13px}.ot-summary{background:#fff;border:1px solid #dce5f4;border-radius:14px;padding:15px 20px;margin-bottom:15px;color:#405c7e}.ot-progress{height:9px;background:#edf2fa;border-radius:20px;overflow:hidden;margin-top:10px}.ot-progress>div{height:100%;background:#2574ef;border-radius:20px;transition:width .2s}.ot-tabs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:20px}.ot-tabs button{border:1px solid #d7e3f3;background:#fff;border-radius:13px;padding:17px;text-align:left;cursor:pointer;color:#203a5b;font:inherit}.ot-tabs button.selected{border-color:#3175f4;background:#edf4ff}.ot-tabs strong,.ot-tabs small{display:block}.ot-tabs small{color:#7487a0;margin-top:5px}.ot-search-label{display:block;color:#415a7a;font-weight:700;font-size:13px;margin-bottom:8px}.ot-search{width:100%;box-sizing:border-box;border:1px solid #cfdbed;background:#fff;border-radius:11px;padding:13px 15px;font:inherit;margin-bottom:16px}.ot-list{display:grid;gap:10px}.ot-item{background:#fff;border:1px solid #dce5f3;border-radius:13px;overflow:hidden}.ot-item summary{display:flex;align-items:center;gap:12px;padding:17px;cursor:pointer;color:#1a3456;list-style:none}.ot-item summary::-webkit-details-marker{display:none}.ot-item summary strong{flex:1}.ot-num{color:#2c6de0;font-weight:800;font-size:13px}.ot-arrow{font-size:22px;color:#6981a0}.ot-item[open] .ot-arrow{transform:rotate(180deg)}.ot-detail{border-top:1px solid #e8edf5;padding:18px 20px 20px 45px;line-height:1.75;color:#344d6e;overflow-wrap:anywhere}.ot-done{display:flex;align-items:center;gap:8px;margin-top:18px;font-weight:700;color:#25664b;cursor:pointer}.ot-done input{width:18px;height:18px}.ot-bottom{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:20px}.ot-bottom button{border:1px solid #cbd9ee;border-radius:10px;background:#fff;color:#1d4a82;padding:12px 16px;cursor:pointer;font-weight:700}.ot-bottom button.ot-primary{background:#2167ed;color:white;border-color:#2167ed}.ot-empty{color:#7184a1;padding:18px}@media(max-width:650px){.ot-tabs{grid-template-columns:1fr}.ot-detail{padding:16px}.ot-intro{align-items:flex-start}}\n</style>"
s = s.replace('</head>', operations_training_css + '</head>', 1)
home_navigation = """<script>
document.addEventListener('click',function(event){
 const shortcut=event.target.closest('[data-target-view]');
 if(!shortcut)return;
 const target=shortcut.dataset.targetView;
 const sidebar=document.querySelector('aside [data-view="'+target+'"]');
 if(!sidebar||!document.getElementById(target))return;
 sidebar.click();
 window.scrollTo({top:0,behavior:'smooth'});
});
</script>"""
s = s.replace('</body>', home_navigation + '</body>', 1)

quick_requests_css = '''<style>
#quickRequestsApp{max-width:850px}.qr-tabs{display:flex;gap:12px;margin-bottom:18px}.qr-tabs button{border:1px solid #d5e2f5;background:#fff;border-radius:13px;padding:15px 22px;font-size:16px;font-weight:750;color:#1a3455;cursor:pointer}.qr-tabs button.selected{background:#e9f2ff;border:2px solid #1769f6;color:#1258c5;padding:14px 21px}.qr-panel{background:#fff;border:1px solid #dbe6f5;border-radius:18px;padding:26px;box-shadow:0 8px 24px #17385e0a}.qr-grid{display:block}.qr-full{grid-column:1/-1}.qr-grid label{font-weight:700;color:#1c3455;font-size:14px;display:block;margin:15px 0 7px}.qr-grid input,.qr-grid select,.qr-grid textarea{display:block;width:100%;box-sizing:border-box;border:1px solid #cbd9eb;border-radius:10px;padding:12px;font:inherit;background:#fff;color:#173253}.qr-grid textarea{resize:vertical}.qr-note{margin:0;background:#eef5ff;border-radius:10px;padding:13px;color:#506b91}.qr-remember{display:flex;align-items:center;gap:8px;margin-top:18px;font-size:14px;color:#526d8e}.qr-actions{display:flex;align-items:center;gap:15px;margin-top:20px;flex-wrap:wrap}.qr-submit{background:#1769f6;border:0;border-radius:11px;color:#fff;padding:13px 22px;font-weight:800;cursor:pointer}.qr-submit:disabled{opacity:.55;cursor:wait}#qr-status{color:#526d8e;line-height:1.5}@media(max-width:650px){.qr-grid{grid-template-columns:1fr}.qr-panel{padding:16px}.qr-tabs button{flex:1;padding:12px 8px;font-size:14px}}
</style>'''
s = s.replace('</head>', quick_requests_css + '</head>', 1)
css = '''<style>
#trainingMaterialsApp{max-width:1080px}.tm-head,.tm-actions,.tm-add{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:18px}.tm-head{justify-content:space-between}.tm-head p{color:#607896}.tm-actions button,.tm-head button,.tm-card button,.tm-add button,.tm-blockbar button{border:1px solid #cad9ec;background:#edf3fc;color:#24466e;border-radius:9px;padding:9px 12px;cursor:pointer;font-weight:700}.tm-actions .tm-primary,.tm-head .tm-primary{background:#1769f6;color:white;border-color:#1769f6}.tm-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px}.tm-card,.tm-article,.tm-form{background:#fff;border:1px solid #dce6f3;border-radius:16px;padding:22px;box-shadow:0 8px 24px #17385e0a}.tm-card h3{margin:8px 0}.tm-card p,.tm-summary{color:#607896;line-height:1.6}.tm-status{font-size:12px;color:#59708d}.tm-article{max-width:860px;line-height:1.7}.tm-article h2{font-size:28px}.tm-article figure{margin:24px 0}.tm-article img,.tm-article video{display:block;max-width:100%;max-height:680px;border-radius:12px}.tm-article figcaption{color:#7184a2;font-size:13px;margin-top:7px}.tm-prose{white-space:normal;overflow-wrap:anywhere}.tm-video{position:relative;padding-bottom:56.25%;height:0}.tm-video iframe{position:absolute;inset:0;width:100%;height:100%;border:0;border-radius:12px}.tm-draft{color:#9a6418}.tm-form label,.tm-block label{display:block;font-weight:700;margin:12px 0}.tm-form input:not([type=file]),.tm-form textarea{display:block;width:100%;font:inherit;border:1px solid #cbd9eb;border-radius:10px;padding:11px;margin-top:6px}.tm-block{border:1px solid #dce6f3;border-radius:13px;padding:16px;margin:12px 0;background:#f8fbff}.tm-blockbar{display:flex;align-items:center;justify-content:space-between;gap:8px}.tm-blockbar button{padding:5px 10px;margin-left:4px}.tm-add{margin:16px 0}.tm-add span{width:100%;font-weight:700}.tm-upload{padding:10px 0}.tm-upload small{display:block;color:#607896;margin-top:5px}.tm-notice:not(:empty){background:#eaf2ff;color:#1b528e;border-radius:10px;padding:12px;margin-bottom:15px}.tm-error{color:#b9323b}
.script-search-wrap{display:flex;align-items:center;gap:14px;margin-bottom:18px}.script-search-wrap .faq-search{flex:1}.script-total{white-space:nowrap;color:#607896}.scripts-layout{display:grid;grid-template-columns:285px minmax(0,1fr);gap:18px}.scripts-folders,.scripts-content{background:#fff;border:1px solid #dce6f3;border-radius:16px;box-shadow:0 8px 24px #17385e0a}.scripts-folders{padding:18px;height:max-content}.scripts-folders h3{margin:3px 8px 12px}.script-folder{width:100%;border:0;background:transparent;border-radius:9px;padding:10px 11px;display:flex;justify-content:space-between;gap:10px;text-align:left;color:#203b5d;cursor:pointer;font:inherit}.script-folder.selected{background:#e6efff;color:#075de7;font-weight:700}.scripts-content{padding:20px}.scripts-content-head{border-bottom:1px solid #dce6f3;margin:-20px -20px 18px;padding:18px 20px}.scripts-content-head h3{margin:0 0 4px;font-size:22px}.scripts-content-head p{margin:0;color:#7184a2}.script-card{border:1px solid #d6e2f1;border-radius:13px;margin-bottom:14px;overflow:hidden}.script-card-head{display:flex;align-items:center;gap:10px;background:#f2f7ff;padding:12px 14px}.script-card-head strong{flex:1}.script-num{background:#dceaff;color:#0861df;border-radius:8px;padding:5px 7px;font-weight:800}.script-text{padding:15px 17px;line-height:1.65}.script-category-label{padding:10px 17px 0;color:#7184a2;font-size:12px;font-weight:700}.script-copy{float:none;margin-left:auto}.call-row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-bottom:14px}.call-cell{position:relative;background:#fff;border:1px solid #dce6f3;border-radius:14px;padding:17px 17px 52px;box-shadow:0 6px 18px #17385e08;min-width:0}.call-cell-text{white-space:pre-line;line-height:1.6;overflow-wrap:anywhere}.call-copy{position:absolute;right:14px;bottom:12px;float:none;margin-left:auto}.call-row:has(.call-cell:only-child){grid-template-columns:1fr}.call-section{grid-template-columns:1fr}.call-section .call-cell{background:#eaf2ff;border-color:#c9dbf7;padding-bottom:17px;font-size:18px;font-weight:800}.call-section .call-copy{display:none}@media(max-width:900px){.scripts-layout{grid-template-columns:1fr}.scripts-folders{display:block}.script-search-wrap{align-items:stretch;flex-direction:column}.script-total{padding-left:3px}.call-row{grid-template-columns:1fr}}
</style>'''
s = s.replace('</head>', css + '</head>', 1)

css += '''<style>
#callTrainingApp{max-width:1100px}.ct-intro{display:flex;align-items:center;gap:18px;background:linear-gradient(120deg,#e8f1ff,#f8fbff);border:1px solid #d4e3f8;border-radius:18px;padding:22px 26px;margin-bottom:22px}.ct-intro-icon{font-size:34px;background:white;border-radius:14px;padding:12px}.ct-intro h3{margin:0 0 6px;font-size:21px}.ct-intro p{margin:0;color:#5f7594;line-height:1.5}.ct-tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-bottom:20px}.ct-tabs button{text-align:left;display:flex;flex-direction:column;gap:8px;padding:19px;border:1px solid #dce6f3;border-radius:16px;background:white;cursor:pointer;color:#203858;font:inherit;box-shadow:0 5px 16px #17385e08}.ct-tabs button>span{font-size:25px}.ct-tabs strong{font-size:17px}.ct-tabs small{color:#607896;line-height:1.5;font-size:12px}.ct-tabs button.selected{border:2px solid #1769f6;background:#edf4ff;padding:18px}.ct-panel{background:white;border:1px solid #dce6f3;border-radius:18px;padding:26px;box-shadow:0 8px 24px #17385e0a}.ct-panel-heading{display:flex;align-items:center;gap:15px;padding-bottom:18px;border-bottom:1px solid #e4ebf5}.ct-panel-heading>span{font-size:29px}.ct-panel-heading h3{margin:0 0 5px;font-size:24px}.ct-panel-heading p{margin:0;color:#667d9c}.ct-steps{display:grid;gap:13px;margin-top:20px}.ct-step{display:flex;gap:16px;background:#f7faff;border:1px solid #e5edf8;border-radius:13px;padding:18px}.ct-number{flex:0 0 37px;height:37px;display:grid;place-items:center;background:#e0ecff;border-radius:11px;color:#1260d6;font-weight:800}.ct-step-body{min-width:0;line-height:1.75;white-space:pre-line}.ct-step-body p{margin:0}.ct-step-body ul{margin:0;padding-left:19px}.ct-step-body li{margin-bottom:6px}.ct-next{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:23px}.ct-next button{border:1px solid #c8d9f0;background:#f4f8ff;border-radius:10px;padding:11px 16px;cursor:pointer;font-weight:750;color:#1c5596}.ct-next .ct-next-primary{background:#1769f6;color:#fff;border-color:#1769f6}@media(max-width:750px){.ct-tabs{grid-template-columns:1fr}.ct-panel{padding:16px}.ct-intro{padding:16px}.ct-step{padding:13px}}
</style>'''
s = s.replace('</head>', css + '</head>', 1)

css += '''<style>
.ct-import{background:#eef5ff;border:1px solid #cbdffc;border-radius:14px;padding:18px 20px;margin-bottom:20px}.ct-import strong{color:#174a8c}.ct-import p{color:#57708f;line-height:1.55;margin:8px 0}.ct-import input{display:block;max-width:100%;margin-top:12px}.ct-shot{margin:3px 0 14px 53px;background:#fff;border:1px solid #dbe7f5;border-radius:14px;padding:13px;max-width:850px}.ct-shot img{display:block;width:100%;height:auto;max-height:580px;object-fit:contain;border-radius:9px}.ct-shot figcaption{font-size:13px;color:#647c9c;margin-top:9px;text-align:center}@media(max-width:750px){.ct-shot{margin-left:0}}
</style>'''
s = s.replace('</head>', css + '</head>', 1)

loaders = '<script src="scripts-data-1.js"></script><script src="scripts-data-2.js"></script><script src="scripts-data-3.js"></script><script src="scripts-ui.js"></script><script src="call-scripts-data.js"></script><script src="call-scripts-ui.js"></script><script src="refusal-data.js"></script><script src="refusal-ui.js"></script><script src="boxes-ui.js"></script><script src="order-rules-ui.js"></script><script src="access-control.js?v=20261103-full-cat"></script><script src="task-board.js?v=3"></script><script src="https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js" defer></script><script src="call-training-guide.js?v=1"></script><script src="call-training-ui.js?v=3"></script><script src="quick-requests.js?v=1"></script><script src="training-materials.js?v=6"></script>'
# Product catalog scripts intentionally not loaded while feature is disabled.
loaders += '<script src="ttn.js?v=3"></script><script src="boss-dashboard.js?v=4"></script>'
# Keep the negative-review process polling until a confirmed terminal state.
s = s.replace("setStatus(id,d.status==='started'?'running':'busy','⏳ '+d.message)}catch(e){setStatus(id,'error','❌ '+e.message)}}async function runOrderCount()",
"""setStatus(id,d.status==='started'?'running':'busy','⏳ '+d.message);if(d.status==='started'){clearInterval(timers[id]);timers[id]=setInterval(async()=>{try{const state=await jf(API+'/negative/status');if(state.status==='running')setStatus(id,'running','⏳ '+state.message);else if(state.status==='success'||state.status==='error'){clearInterval(timers[id]);setStatus(id,state.status,(state.status==='success'?'✅ ':'❌ ')+state.message)}}catch(e){clearInterval(timers[id]);setStatus(id,'error','❌ '+e.message)}},2000)}}catch(e){setStatus(id,'error','❌ '+e.message)}}async function runOrderCount()""",1)

# The one-click negative export is the supported workflow. Remove legacy
# probe buttons from both negative views; they were useful during discovery
# but now confuse the production interface.
negative_export_fix = r'''<script>
(function(){
  const apiBase = '/api';
  const retryButton = document.createElement('button');
  retryButton.type = 'button';
  retryButton.id = 'negativeRetryFailed';
  retryButton.textContent = '🔄 Повторити невдалі';
  retryButton.className = 'run secondary';
  retryButton.style.cssText = 'display:none;margin:10px 8px 6px 0';
  const exportButton = document.querySelector('#negative-reviews button[onclick*="runNegative"]');
  if(exportButton) exportButton.insertAdjacentElement('afterend', retryButton);
  const repairButton = document.createElement('button');
  repairButton.type='button';repairButton.className='run';repairButton.textContent='Довантажити відсутні посилання';
  if(exportButton) retryButton.insertAdjacentElement('afterend',repairButton);
  repairButton.addEventListener('click',()=>window.runNegative('repair-links','negativeReviewsStatus'));
  let retryState = null;
  function syncRetry(state){
    retryState = state?.retry_available && state?.process === 'reviews' ? state : null;
    retryButton.style.display = retryState ? 'inline-block' : 'none';
    retryButton.disabled = !!state?.running;
    retryButton.title = retryState ? 'Повторити тільки невдалі магазини за ' + retryState.since + ' — ' + retryState.until : '';
  }
  fetch(apiBase + '/negative/export-status', {cache:'no-store'})
    .then(r=>r.ok?r.json():null).then(syncRetry).catch(()=>{});
  retryButton.addEventListener('click', () => {
    if(!retryState)return;
    const count = retryState.retry_shop_ids?.length || 0;
    if(!confirm('Повторити перевірку тільки ' + count + ' невдалих магазинів за попередній період ' + retryState.since + ' — ' + retryState.until + '?'))return;
    window.runNegative('reviews', 'negativeReviewsStatus', true);
  });
  window.runNegative = async function(processName, statusId, retryFailed=false){
    const el = document.getElementById(statusId);
    if(!el) return;
    const date = document.getElementById('negativeReviewsDate')?.value || '';
    const endDate = document.getElementById('negativeReviewsDateTo')?.value || date;
    if(['reviews','repair-links'].includes(processName) && !retryFailed && !date){
      el.textContent = '❌ Виберіть дату вигрузки.';
      return;
    }
    if(['reviews','repair-links'].includes(processName) && !retryFailed && endDate < date){
      el.textContent = '❌ Дата «до» не може бути раніше дати «від».';
      return;
    }
    el.textContent = retryFailed ? '⏳ Повторюємо лише невдалі магазини…' : '⏳ Запускаємо вигрузку в тестову таблицю…';
    syncRetry(null);
    const button = document.querySelector('#negative-reviews button[onclick*="runNegative"]');
    if(button && processName === 'reviews') button.disabled = true;
    retryButton.disabled = true;
    repairButton.disabled = true;
    let poll;
    const finish = (message, failed) => {
      if(poll) clearInterval(poll);
      if(button) button.disabled = false;
      retryButton.disabled = false;
      repairButton.disabled = false;
      el.textContent = (failed ? '❌ ' : '✅ ') + message;
    };
    try {
      const response = await fetch(apiBase + (retryFailed ? '/negative/retry-failed' : '/negative/run/' + encodeURIComponent(processName)), {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({since:date,until:endDate}),
        cache:'no-store'
      });
      const raw = await response.text();
      let data;
      try { data = JSON.parse(raw); } catch (_) {
        throw Error('HTTP ' + response.status + ': ' + raw.slice(0,160));
      }
      if(!response.ok || data.status === 'error') throw Error(data.message || 'HTTP '+response.status);
      if(data.status !== 'started') throw Error(data.message || 'Процес не запущено');
      el.textContent = '⏳ ' + (data.message || 'Вигрузка виконується…');
      window.__negativeStatusFailures = 0;
      poll = setInterval(async () => {
        try {
          const statusResponse = await fetch(apiBase + '/negative/export-status', {cache:'no-store'});
          if(!statusResponse.ok) {
            const details = (await statusResponse.text()).slice(0,220);
            throw Error('HTTP '+statusResponse.status+(details ? ': '+details : ''));
          }
          const state = await statusResponse.json();
          window.__negativeStatusFailures = 0;
          if(state.status === 'success'){ syncRetry(state); finish(state.message || 'Вигрузку завершено.', false); }
          else if(state.status === 'error'){ syncRetry(state); finish(state.message || 'Помилка вигрузки.', true); }
          else if(state.status === 'running') el.textContent = '⏳ '+(state.message || 'Вигрузка виконується…');
        } catch (error) {
          // A temporary status-request failure must not be interpreted as
          // an export failure. Keep polling a few times without relaunching.
          window.__negativeStatusFailures = (window.__negativeStatusFailures || 0) + 1;
          el.textContent = '⚠️ Перевірка стану (' + window.__negativeStatusFailures + '/5): ' + error.message + '. Вигрузку повторно не запускайте.';
          if(window.__negativeStatusFailures >= 5) {
            clearInterval(poll);
            repairButton.disabled = false;
            if(button) button.disabled = false;
            el.textContent = '⚠️ Статус недоступний: ' + error.message + '. Результат вигрузки невідомий. Спочатку перевірте тестову таблицю.';
          }
        }
      }, 2500);
    } catch(error) { finish(error.message, true); fetch(apiBase + '/negative/export-status', {cache:'no-store'}).then(r=>r.ok?r.json():null).then(syncRetry).catch(()=>{}); }
  };
})();
</script>'''
s = s.replace('</body>', negative_export_fix + '</body>', 1)

pos = s.rfind('<script>')
if pos < 0:
    raise SystemExit('Main frontend script not found')
s = s[:pos] + loaders + s[pos:]

# Render the operations internship on the server side as a resilient fallback.
# The content is visible even when browser JavaScript is blocked or fails to initialize.
import json as _operations_json
import html as _operations_html
_operations_raw = Path('netlify/operations-training-guide.js').read_text(encoding='utf-8')
_operations_data = _operations_json.loads(_operations_raw.split('=', 1)[1].strip().rstrip(';'))
_operations_cards = []
for _section in _operations_data['sections']:
    _operations_cards.append('<h3 style="margin:24px 0 12px;color:#173456">' + _operations_html.escape(_section['title']) + '</h3>')
    for _number, _item in enumerate(_section['items'], 1):
        _title = _operations_html.escape(_item[0])
        _body = _operations_html.escape(_item[1]).replace('\n\n', '</p><p style="margin:14px 0;line-height:1.8">').replace('\n', '<br>')
        _body = '<p style="margin:14px 0;line-height:1.8">' + _body + '</p>'
        _operations_cards.append('<details style="background:white;border:1px solid #dce5f3;border-radius:12px;margin-bottom:10px;padding:17px 20px"><summary style="cursor:pointer;font-weight:700;color:#183454">' + str(_number).zfill(2) + '. ' + _title + '</summary><div style="margin-top:14px;line-height:1.75;color:#405878">' + _body + '</div></details>')
_operations_fallback = '<div class="ot-server-fallback" style="max-width:1100px"><div style="background:white;border:1px solid #dce5f3;border-radius:14px;padding:18px 22px;color:#456280">🎓 Навчальна програма · 20 тем. Натисніть на назву теми, щоб прочитати інструкцію.</div>' + ''.join(_operations_cards) + '</div>'
s = s.replace('<div id="operationsTrainingApp"></div>', '<div id="operationsTrainingApp">' + _operations_fallback + '</div>', 1)

# Embed the small operations training scripts in the generated HTML.
# This keeps the training view functional even if Cloudflare serves stale/missing JS assets.
operations_guide_js = Path('netlify/operations-training-guide.js').read_text(encoding='utf-8')
operations_ui_js = Path('netlify/operations-training-ui.js').read_text(encoding='utf-8')
operations_inline = ('<script>\n' + operations_guide_js + '\n' + operations_ui_js + '\n</script>')
s = s.replace('</body>', operations_inline + '</body>', 1)


# Review conversion analytics: separate call-center view, no changes to existing workflows.
review_analytics_html = '''<section class="view" id="call-review-analytics">
<div class="pagehead"><div class="pageicon">📊</div><div><h2>Продзвін — Аналітика</h2><p>Збір аналітики за обраний період та аналіз ефективності продзвону.</p></div></div>
<div class="card"><h3>Аналітика відгуків</h3><div class="control"><label>Дата створення замовлень — від</label><input type="date" id="callAnalyticsSince"></div>
<div class="control"><label>До</label><input type="date" id="callAnalyticsUntil"></div>
<button class="run" id="callAnalyticsRun" onclick="runCallReviewAnalytics()">📊 Запустити аналітику</button>
<button class="run" id="callAnalyticsWrite" onclick="runCallReviewAnalytics('labels')">📝 Записати статистику продзвону</button>
<button class="run" id="callAnalyticsReviews" onclick="runCallReviewAnalytics('reviews')">🔎 Перевірити та записати відгуки після продзвону</button>
<button class="run" id="callAnalyticsDiagnostic" onclick="runCallReviewAnalytics('diagnostic')">🛠 Діагностика Prom (3 магазини)</button>
<div class="status" id="callAnalyticsStatus">Готово до запуску.</div>
<div id="callAnalyticsResults" style="margin-top:16px"></div></div>
<div class="card"><h3>Аналітика КТВ</h3><div class="control"><label>Дата від</label><input type="date" id="ktvSince" min="2026-11-01"></div>
<div class="control"><label>До</label><input type="date" id="ktvUntil"></div>
<button class="run" id="ktvRun" type="button">📊 Розрахувати КТВ</button>
<button class="run" id="ktvWrite" type="button">📝 Записати КТВ в Аналітика 2.0</button>
<div id="ktvConfirm" hidden style="margin:12px 0"><p>Підтвердити запис КТВ за вибрані дати?</p><button type="button" class="run" id="ktvConfirmYes">Підтвердити запис</button><button type="button" id="ktvConfirmNo">Скасувати</button></div><div class="status" id="ktvAnalyticsStatus" role="status" aria-live="polite">Готово до запуску.</div><div id="ktvResults" style="margin-top:16px;overflow:auto"></div></div></section>'''
s = s.replace('<div class="sub" data-view="call-review-check">• Перевірка відгуків</div>',
              '<div class="sub" data-view="call-review-check">• Перевірка відгуків</div><div class="sub" data-view="call-review-analytics">• Аналітика</div>',1)
s = s.replace('<section class="view" id="negative-reviews">',review_analytics_html+'<section class="view" id="negative-reviews">',1)
review_analytics_js = r'''<script>
(function(){
 const $=id=>document.getElementById(id);
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const n=v=>Number(v||0).toLocaleString('uk-UA');
 const columns=[['orders','Замовлень'],['finalized','Завершено 30 днів'],['before_call','Відгук уже був'],['new_after_processing','Нові відгуки'],['without_review','Без відгуку'],['pending_30_days','Очікують 30 днів'],['unverified','Не перевірено'],['new_review_rate','Конверсія, %']];
 function table(title,rows){
  const keys=Object.keys(rows||{});
  if(!keys.length)return '';
  return '<h3 style="margin:20px 0 10px">'+esc(title)+'</h3><div style="overflow:auto"><table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr><th style="padding:8px;text-align:left">Група</th>'+columns.map(c=>'<th style="padding:8px;text-align:right">'+esc(c[1])+'</th>').join('')+'</tr></thead><tbody>'+keys.map(k=>'<tr><td style="padding:8px;border-top:1px solid #e1e7f0">'+esc(k)+'</td>'+columns.map(([field])=>'<td style="padding:8px;text-align:right;border-top:1px solid #e1e7f0">'+(rows[k][field]==null?'—':esc(field==='new_review_rate'?rows[k][field]+'%':n(rows[k][field])))+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 }
 function render(data){
  const info=data.summary||{};
  const metrics=[['Усього замовлень',info.orders],['Завершено 30 днів',info.finalized],['Відгук уже був',info.before_call],['Нові відгуки',info.new_after_processing],['Без відгуку',info.without_review],['Конверсія',info.new_review_rate==null?'—':info.new_review_rate+'%']];
  $('callAnalyticsResults').innerHTML='<div style="display:flex;flex-wrap:wrap;gap:10px">'+metrics.map(([label,value])=>'<div style="background:#f3f7fc;border-radius:10px;padding:12px;min-width:140px"><div style="font-size:12px;color:#52647b">'+esc(label)+'</div><strong style="font-size:22px">'+esc(typeof value==='number'?n(value):value??'0')+'</strong></div>').join('')+'</div>'+
  table('За вкладками',data.by_tab)+table('За мітками',data.by_label)+table('За магазинами',data.by_shop)+
  '<p style="margin-top:16px">Не перевірено: '+n(info.unverified)+' · Очікують 30 днів: '+n(info.pending_30_days)+' · Не зіставлено замовлень: '+n(data.missing_identity)+'</p>'+
  ((data.unavailable_shops||[]).length?'<p>⚠️ Помилки магазинів: '+esc(data.unavailable_shops.join(', '))+'</p>':'')+
  ((data.unmapped_shops||[]).length?'<p>⚠️ Немає доступу до магазинів: '+esc(data.unmapped_shops.join(', '))+'</p>':'')+
  (data.matching_warning?'<p style="color:#b45309;font-weight:700">⚠️ '+esc(data.matching_warning)+'</p>':'')+
  '<p>Виключено замовлень закритого магазину Bybka: '+n(data.excluded_shop_rows)+'</p>'+ 
  '<p>Діагностика Prom: отримано відгуків '+n(data.prom_reviews_inspected)+' · збігів за номером замовлення '+n(data.matching_order_ids)+'</p>'+
  '<h3 style="margin:20px 0 10px">Діагностика зіставлення за магазинами</h3><div style="overflow:auto"><table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr>'+['Магазин','ID замовлень у таблиці','Відгуків Prom','Відгуків із ID','Без ID','Збігів ID'].map(t=>'<th style="padding:8px;text-align:left">'+esc(t)+'</th>').join('')+'</tr></thead><tbody>'+Object.entries(data.diagnostics_by_shop||{}).map(([k,v])=>'<tr>'+[k,v.selected_order_ids,v.prom_reviews_in_period,v.prom_reviews_with_order_id,v.prom_reviews_without_order_id,v.unique_matching_order_ids].map(x=>'<td style="padding:8px;border-top:1px solid #e1e7f0">'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'+
  '<p style="font-size:12px;color:#65758b">'+esc(data.note||'')+'</p>';
 }
 window.runCallReviewAnalytics=async function(mode=null){
  const write=mode==='labels'||mode==='reviews';
  const since=mode==='diagnostic'?'2026-10-24':$('callAnalyticsSince').value,until=mode==='diagnostic'?'2026-10-24':$('callAnalyticsUntil').value,button=$('callAnalyticsRun'),status=$('callAnalyticsStatus');
  if(!since||!until||since>until){status.textContent='Виберіть правильний період.';return;}
  if(write&&!confirm(mode==='labels'?'Оновити N, P–W, AB–AC у вкладці Аналітика 2.0?':'Перевірити Prom та оновити X–AA у вкладці Аналітика 2.0?'))return;
  const writeButton=$('callAnalyticsWrite'),reviewsButton=$('callAnalyticsReviews');$('callAnalyticsDiagnostic').disabled=writeButton.disabled=reviewsButton.disabled=true;
  button.disabled=true;$('callAnalyticsResults').innerHTML='';status.textContent='Запускаємо…';
  try{
   const response=await fetch('/api/call-reviews/analytics/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({since,until,write,mode})});
   const data=await response.json();if(!response.ok)throw Error(data.error||data.message||'Помилка запуску');
   let attempts=0;
   const poll=async()=>{
    try{
     const response=await fetch('/api/call-reviews/analytics/status',{cache:'no-store'});
     if(!response.ok)throw Error('Не вдалося отримати статус');
     const state=await response.json();
     if(state.run_id!==data.run_id)throw Error('Стан іншого запуску');
     status.textContent=state.message||state.status;
     if(state.status==='running'&&attempts++<600){setTimeout(poll,3000);return;}
     button.disabled=false;$('callAnalyticsDiagnostic').disabled=writeButton.disabled=reviewsButton.disabled=false;
     if(state.summary)render(state);
     if(state.status==='error')status.textContent='❌ '+state.message;
     if(state.status==='partial'&&!write)status.textContent='⚠️ Частковий результат. Перевірте неповні магазини та розбіжності.';
    }catch(e){button.disabled=false;$('callAnalyticsDiagnostic').disabled=writeButton.disabled=reviewsButton.disabled=false;status.textContent='⚠️ '+e.message+' — перевірте статус перед повторним запуском';}
   };poll();
  }catch(e){button.disabled=false;$('callAnalyticsDiagnostic').disabled=writeButton.disabled=reviewsButton.disabled=false;status.textContent='❌ '+e.message;}
 };
})();
</script>'''
ktv_analytics_js = r'''
(function(){
 let busy=false,pending=null;
 const $=id=>document.getElementById(id);
 const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 function setStatus(message){const el=$('ktvAnalyticsStatus');if(el)el.textContent=message;}
 async function json(url,options={}){
  const response=await fetch(url,{...options,cache:'no-store'});
  const data=await response.json().catch(()=>({}));
  if(!response.ok)throw Error(data.error||data.message||('HTTP '+response.status));
  return data;
 }
 async function runKtvAnalytics(write,period){
  if(busy)return;
  if(!period.since||!period.until||period.since>period.until){setStatus('❌ Виберіть коректний період.');return;}
  busy=true;
  const run=$('ktvRun'),writeBtn=$('ktvWrite'),results=$('ktvResults');
  if(run)run.disabled=true;if(writeBtn)writeBtn.disabled=true;
  if(results)results.textContent='';
  const startedAt=Date.now();
  setStatus(write?'⏳ Запускаємо запис КТВ…':'⏳ Запускаємо розрахунок КТВ…');
  try{
   const started=await json('/api/ktv/analytics/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({since:period.since,until:period.until,write})});
   if(!started.run_id)throw Error('Сервер не повернув ідентифікатор запуску.');
   setStatus(write?'⏳ Запис КТВ запущено. Очікуємо перевірку таблиці…':'⏳ Розрахунок КТВ запущено. Очікуємо результат…');
   for(let i=0;i<600;i++){
    await sleep(2000);
    const state=await json('/api/ktv/analytics/status?run_id='+encodeURIComponent(started.run_id)+'&ts='+Date.now());
    if(state.run_id!==started.run_id){
     setStatus('⚠️ Запуск ще виконується, але сервер повернув стан іншого процесу. Перевіряємо далі…');
     continue;
    }
    if(state.status==='running'){
     const elapsed=Math.floor((Date.now()-startedAt)/1000);
     setStatus('⏳ '+(state.message||(write?'Записуємо КТВ…':'Розраховуємо КТВ…'))+' Минуло '+elapsed+' с.');
     continue;
    }
    if(state.status==='error')throw Error(state.message||'Помилка обробки КТВ.');
    if(state.status!=='success')throw Error('Невідомий стан процесу: '+state.status);
    setStatus('✅ '+(state.message||(write?'КТВ записано.':'Розрахунок КТВ завершено.')));
    const cols=[['orders','КТВ'],['successful','Успішні'],['success_pct','% успішних'],['agreed','Погодились чекати'],['agreed_pct','% погодились'],['saved','Врятовані'],['saved_pct','% врятованих'],['refused','Неврятовані'],['refused_pct','% неврятованих']];
    if(results&&Array.isArray(state.days)){
     const table=document.createElement('table');table.style.cssText='width:100%;border-collapse:collapse;font-size:13px';
     function row(values,head=false){const tr=table.insertRow();for(const value of values){const cell=document.createElement(head?'th':'td');cell.style.cssText='padding:8px;border-bottom:1px solid #dbe3ef;text-align:left';cell.textContent=value??'—';tr.appendChild(cell);}}
     row(['Дата',...cols.map(c=>c[1])],true);
     for(const day of [...state.days,{date:'Разом',...(state.summary||{})}])row([day.date,...cols.map(([key])=>day[key]==null?'—':day[key]+(key.endsWith('_pct')?'%':''))]);
     results.appendChild(table);
    }
    return;
   }
   throw Error('Минуло 20 хвилин очікування. Процес може ще працювати на сервері — не запускайте його повторно, доки не перевірите стан.');
  }catch(error){
   setStatus('❌ '+(error&&error.message?error.message:String(error)));
  }finally{
   busy=false;if(run)run.disabled=false;if(writeBtn)writeBtn.disabled=false;
  }
 }
 function choose(write){
  if(busy||pending)return;
  const period={since:$('ktvSince')?.value,until:$('ktvUntil')?.value};
  if(!period.since||!period.until||period.since>period.until){setStatus('❌ Виберіть коректний період.');return;}
  if(!write){runKtvAnalytics(false,period);return;}
  pending=period;
  const confirmBox=$('ktvConfirm');
  if(confirmBox)confirmBox.hidden=false;
  $('ktvRun').disabled=true;$('ktvWrite').disabled=true;
  setStatus('Підтвердіть запис КТВ за '+period.since+' — '+period.until+'.');
 }
 function init(){
  const run=$('ktvRun'),write=$('ktvWrite'),yes=$('ktvConfirmYes'),no=$('ktvConfirmNo');
  if(!run||!write||!yes||!no||!$('ktvAnalyticsStatus'))return;
  run.addEventListener('click',()=>choose(false));
  write.addEventListener('click',()=>choose(true));
  yes.addEventListener('click',()=>{
   if(!pending)return;
   const period=pending;pending=null;
   $('ktvConfirm').hidden=true;
   setStatus('⏳ Підтвердження отримано. Починаємо запис КТВ…');
   runKtvAnalytics(true,period);
  });
  no.addEventListener('click',()=>{
   pending=null;$('ktvConfirm').hidden=true;
   run.disabled=false;write.disabled=false;
   setStatus('Запис скасовано.');
  });
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
'''
s = s.replace('</body>',review_analytics_js+'<script>'+ktv_analytics_js+'</script></body>',1)

# Replace the old read-only review preview with order-date verification and Sheets updates.
s = s.replace(
    'Відгуки про компанію на Prom за датою залишення. Тестовий перегляд без змін у робочій таблиці.',
    'Оберіть дати створення замовлень. Перевіряємо відгуки на Prom та проставляємо «є відгук» у таблиці.',
    1,
)
s = s.replace('onclick="runCallReviewPreview()">🔎 Перевірити відгуки (без запису)</button>',
              'onclick="runCallReviewCheck()">🔎 Перевірити та оновити таблицю</button>',1)
check_js = r'''<script>
(function(){
 const el=id=>document.getElementById(id);
 const safe=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 window.runCallReviewCheck=async function(){
  const since=el('callReviewSince').value,until=el('callReviewUntil').value;
  if(!since||!until||since>until){el('callReviewStatus').textContent='❌ Оберіть коректний діапазон дат.';return}
  if(!confirm('Перевірити замовлення за вибраний період та проставити «є відгук» у Google-таблиці лише для підтверджених відгуків?'))return;
  const btn=document.querySelector('#call-review-check button.run');
  btn.disabled=true;
  el('callReviewResult').textContent='';
  try{
   const response=await fetch('/api/call-reviews/check/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({since,until})});
   const started=await response.json();
   if(!response.ok||started.status!=='started')throw Error(started.error||'Не вдалося запустити перевірку');
   const began=Date.now();
   while(Date.now()-began<900000){
    await new Promise(resolve=>setTimeout(resolve,3000));
    const poll=await fetch('/api/call-reviews/check/status',{cache:'no-store'});
    if(!poll.ok)throw Error('Не вдалося отримати результат');
    const d=await poll.json();
    if(d.run_id!==started.run_id)continue;
    el('callReviewStatus').textContent='⏳ '+(d.message||'Перевіряємо…');
    if(d.status==='running')continue;
    if(d.status==='error')throw Error(d.message||'Помилка перевірки');
    el('callReviewStatus').textContent=(d.status==='success'?'✅ ':'⚠️ ')+d.message;
    el('callReviewResult').innerHTML='<strong>Замовлень: '+safe(d.total_orders)+'</strong>'+
     '\nЗнайдено відгуків: '+safe(d.matched)+
     '\nВже було позначено: '+safe(d.already_marked)+
     '\nОновлено рядків: '+safe(d.written)+
     '\nНе перевірено: '+safe(d.unverified)+
     '\nПропущено при записі: '+safe(d.skipped)+
     '\nПомилки магазинів: '+safe((d.unavailable_shops||[]).join(', ')||'немає')+
     '\nНемає доступу: '+safe((d.unmapped_shops||[]).join(', ')||'немає')+
     '\nПомилки запису у вкладках: '+safe((d.write_error_tabs||[]).join(', ')||'немає');
    return;
   }
   throw Error('Перевірка триває надто довго. Перевірте стан перед повторним запуском.');
  }catch(e){el('callReviewStatus').textContent='❌ '+e.message}
  finally{btn.disabled=false}
 };
})();
</script>'''
s = s.replace('</body>',check_js+'</body>',1)


# Negative reviews follow-up: read-only manager-facing report.
if 'data-view="negative-existing"' not in s:
    s=s.replace('<div class="sub" data-view="negative-new-shops">• Нові магазини</div>',
                '<div class="sub" data-view="negative-new-shops">• Нові магазини</div><div class="sub" data-view="negative-existing">• Перевірка наявних відгуків</div>',1)
hanging_html='''<section class="view" id="negative-hanging">
<div class="pagehead"><div class="pageicon">⏳</div><div><h2>Негативні відгуки — Висяки</h2>
<p>Перевіряємо відгуки зі статусом «Перевірити чи редагували» та показуємо зміни оцінок за менеджерами. Таблиця не змінюється.</p></div></div>
<div class="card"><button class="run" id="hangingRun" onclick="runNegativeHanging()">🔎 Перевірити висяки</button>
<div class="status" id="hangingStatus">Готово до перевірки.</div>
<div id="hangingSummary" style="margin-top:12px"></div>
<div id="hangingResults" style="margin-top:12px"></div></div></section>'''
s=s.replace('<section class="view" id="negative-reviews">',hanging_html+'<section class="view" id="negative-reviews">',1)
hanging_js=r'''<script>
(function(){
 const el=id=>document.getElementById(id);
 const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;','\u0027':'&#39;'}[c]));
 function render(d){
  const groups=[['оцінку змінено','✅ Оцінку змінено'],['відгук видалено','🗑️ Відгук видалено'],['ще не редагували','⏳ Ще не редагували'],['не вдалося перевірити','⚠️ Не вдалося перевірити']];
  el('hangingSummary').textContent='Усього: '+d.total+' · Змінено: '+(d.counts?.['оцінку змінено']||0)+' · Не редагували: '+(d.counts?.['ще не редагували']||0)+' · Видалено: '+(d.counts?.['відгук видалено']||0)+' · Не перевірено: '+(d.counts?.['не вдалося перевірити']||0);
  const diagnostics='Прямо перевірено: '+(d.direct_resolved||0)+' · Резервна перевірка: '+(d.direct_fallback||0)+
   ' · Причини: '+Object.entries(d.direct_reasons||{}).map(([k,v])=>k+' ('+v+')').join(', ');
  el('hangingSummary').textContent+=' · '+diagnostics;
  el('hangingResults').innerHTML=groups.map(([status,title])=>{
   const rows=(d.results||[]).filter(r=>r.status===status);
   if(!rows.length)return '';
   return '<h3 style="margin:20px 0 10px">'+title+' ('+rows.length+')</h3><div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr>'+['Менеджер','Магазин','Замовлення','Було','Зараз','Вкладка / рядок','Посилання'].map(x=>'<th style="padding:8px;text-align:left">'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+[r.manager,r.shop,r.order_id||'—',r.original_rating==null?'—':r.original_rating+'/5',r.current_rating==null?'—':r.current_rating+'/5',r.tab+' / '+r.row].map(x=>'<td style="padding:8px;border-top:1px solid #e1e7f0">'+esc(x)+'</td>').join('')+'<td style="padding:8px;border-top:1px solid #e1e7f0">'+(r.link?'<a href="'+esc(r.link)+'" target="_blank" rel="noopener noreferrer">Відгук</a>':'—')+'</td></tr>').join('')+'</tbody></table></div>';
  }).join('');
 }
 window.runNegativeHanging=async function(){
  const button=el('hangingRun');button.disabled=true;
  el('hangingSummary').textContent='';el('hangingResults').innerHTML='';
  try{
   const response=await fetch('/api/negative/hanging/start',{method:'POST'});
   const start=await response.json();
   if(!response.ok||start.status!=='started')throw Error(start.error||'Не вдалося запустити');
   const began=Date.now();
   while(Date.now()-began<900000){
    await new Promise(resolve=>setTimeout(resolve,3000));
    const response=await fetch('/api/negative/hanging/status',{cache:'no-store'});
    if(!response.ok)throw Error('Не вдалося отримати стан перевірки');
    const d=await response.json();
    if(d.run_id!==start.run_id)continue;
    el('hangingStatus').textContent='⏳ '+d.message;
    if(d.status==='running')continue;
    if(d.status==='error')throw Error(d.message);
    el('hangingStatus').textContent=(d.status==='success'?'✅ ':'⚠️ ')+d.message;
    render(d);return;
   }
   throw Error('Час очікування вичерпано. Перевірте стан перед повторним запуском.');
  }catch(e){el('hangingStatus').textContent='❌ '+e.message}
  finally{button.disabled=false}
 };
})();
</script>'''
s=s.replace('</body>',hanging_js+'</body>',1)

# Independent simple parcel check in the existing review-check view.
_simple_anchor = '<pre id="callReviewResult" style="white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px"></pre></div></section>'
if s.count(_simple_anchor) != 1:
    raise SystemExit('Simple parcel check: review view anchor missing')
s = s.replace(_simple_anchor, _simple_anchor[:-10] + "<div class=\"card\"><h3>Перевірка простих посилок</h3><p>Зіставлення номерів замовлень. Запис лише в порожні клітинки I.</p><div class=\"control\"><label for=\"simpleParcelSince\">Дата від</label><input type=\"date\" id=\"simpleParcelSince\"></div><div class=\"control\"><label for=\"simpleParcelUntil\">Дата до</label><input type=\"date\" id=\"simpleParcelUntil\"></div><button class=\"run\" id=\"simpleParcelRun\" onclick=\"runSimpleParcels()\">Перевірити прості посилки</button><div class=\"status\" id=\"simpleParcelStatus\">Готово до перевірки.</div><pre id=\"simpleParcelResult\" style=\"white-space:pre-wrap\"></pre></div>" + '</section>', 1)
s = s.replace('</body>', r'''<script>
window.runSimpleParcels=async function(){
 const el=id=>document.getElementById(id), since=el('simpleParcelSince').value, until=el('simpleParcelUntil').value, btn=el('simpleParcelRun'), status=el('simpleParcelStatus'), result=el('simpleParcelResult');
 if(!since||!until||since>until){status.textContent='Оберіть коректний діапазон дат.';return}
 if(!confirm('Проставити «проста посилка» лише в порожніх клітинках I?'))return;
 btn.disabled=true; result.textContent='';status.textContent='Перевіряємо…';
 try{
 const response=await fetch('/api/call-reviews/simple-parcels/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({since,until})});
 const started=await response.json();
 if(!response.ok||started.status!=='started')throw Error(started.error||started.message||'Помилка запуску');
 const deadline=Date.now()+900000;
 while(Date.now()<deadline){
 await new Promise(resolve=>setTimeout(resolve,2000));
 const r=await fetch('/api/call-reviews/simple-parcels/status',{cache:'no-store'});
 if(!r.ok)throw Error('Не вдалося отримати статус');
 const d=await r.json();
 if(d.run_id!==started.run_id)throw Error('Стан запуску змінився');
 status.textContent=d.message||'Перевіряємо…';
 if(d.status==='running')continue;
 result.textContent=[['Унікальних номерів',d.unique_orders],['Збігів (рядків)',d.matched],['Проставлено міток',d.written],['Пропущено заповнених',d.occupied],['Номерів без збігів',d.unmatched],['Некоректних дат у джерелі',d.invalid_dates],['Рядків зі зміненим номером',d.skipped],['Помилок запису',d.errors]].map(([k,v])=>k+': '+(v??0)).join('\n');
 return;
 }
 throw Error('Час очікування вичерпано; перевірка може ще тривати.');
 }catch(e){status.textContent=e.message}finally{btn.disabled=false}
};
</script>''' + '</body>', 1)


# Isolated temporary technical tools.
s = s.replace('</aside>', '<div class="nav-group" data-nav-group="temporary"><div class="navitem nav-group-title">🧰 Тимчасовий технічний розділ <span class="nav-chevron">⌄</span></div><div class="nav-group-items"><div class="sub" data-view="temporary-positive-export">• Вивантаження позитивних відгуків</div><div class="sub" data-view="temporary-after-call-reviews">• Відгуки після дзвінка</div><div class="sub" data-view="temporary-promo-usage">• Підрахунок використання промокодів</div></div></div></aside>', 1)
s = s.replace('</main>', '<section class="view" id="temporary-promo-usage"><div class="pagehead"><div class="pageicon">🎟️</div><div><h2>Підрахунок використання промокодів</h2><p>Кількість і суми промокодів «Негативні» та «Техвідділ» за датою старту. Перевіряються активні магазини.</p></div></div><div class="card"><div class="positive-toolbar"><div class="positive-date"><label for="promoUsageSince">Дата старту — від</label><input type="date" id="promoUsageSince"></div><div class="positive-date"><label for="promoUsageUntil">Дата старту — до</label><input type="date" id="promoUsageUntil"></div><button class="run" type="button" id="promoUsageRun">🎟️ Порахувати промокоди</button></div><div class="status" id="promoUsageStatus" role="status" aria-live="polite">Готово до запуску.</div><div id="promoUsageProgress" style="margin-top:10px;color:#64748b"></div><div id="promoUsageResults" style="margin-top:18px"></div></div></section></main>', 1)
s = s.replace('</main>', '''<section class="view" id="temporary-after-call-reviews"><div class="pagehead"><div class="pageicon">📞</div><div><h2>Відгуки після дзвінка</h2><p>Кількість клієнтів із міткою «так» у таблиці «Відгуки 2026» та фактичні відгуки, знайдені на Prom.</p></div></div><div class="card"><div class="control"><label for="afterCallSince">Дата створення замовлення — від</label><input type="date" id="afterCallSince"></div><div class="control"><label for="afterCallUntil">До</label><input type="date" id="afterCallUntil"></div><button class="run" type="button" id="afterCallRun">🔎 Перевірити відгуки після дзвінка</button><button class="run" type="button" id="afterCallRetry" disabled>🔁 Перевірити невдалі</button><div class="status" id="afterCallStatus" role="status" aria-live="polite">Готово до запуску.</div><div id="afterCallResults" style="margin-top:16px"></div><div id="afterCallFailures" style="margin-top:12px"></div><div id="afterCallDiagnostics"></div></div></section><section class="view" id="temporary-positive-export"><div class="pagehead"><div class="pageicon">🧰</div><div><h2>Тимчасовий технічний розділ — Вивантаження позитивних відгуків</h2><p>Відгуки про компанію та товар, 4–5 зірок, лише з текстом покупця.</p></div></div><div class="card"><div class="control"><label>Дата від</label><input type="date" id="tempPositiveSince"></div><div class="control"><label>Дата до</label><input type="date" id="tempPositiveUntil"></div><button class="run" type="button" id="tempPositiveRun">Вивантажити відгуки</button><button class="run" type="button" id="tempPositiveRetry" disabled>Повторити невдалі магазини</button><div class="status" id="tempPositiveStatus">Готово до запуску.</div><pre id="tempPositiveFailed" style="white-space:pre-wrap"></pre><a href="https://docs.google.com/spreadsheets/d/1oTIkbR8PHpoK-SW3Dxa6T2MhWSYqkb_tuXgV9fw51VU/edit" target="_blank" rel="noopener">Таблиця результатів</a></div></section>'''+'</main>',1)
s = s.replace('</body>', r'''<script>
(function(){
const $=id=>document.getElementById(id), run=$('tempPositiveRun'), retry=$('tempPositiveRetry'), out=$('tempPositiveStatus');
let busy=false;
async function status(){
 const d=await jf('/api/temporary/positive-export/status',{cache:'no-store'});
 out.textContent=d.message||'Готово до запуску.';
 $('tempPositiveFailed').textContent=(d.failed||[]).map(x=>x.name+': '+x.error).join('\n');
 run.disabled=busy||d.status==='running';retry.disabled=run.disabled||!(d.failed||[]).length;
 return d;
}
async function start(again){
 if(busy)return;
 const since=$('tempPositiveSince').value,until=$('tempPositiveUntil').value;
 if(!again&&(!since||!until||since>until)){out.textContent='Виберіть коректний період.';return;}
 busy=true;run.disabled=retry.disabled=true;
 try{
 await jf('/api/temporary/positive-export/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({since,until,retry:again})});
 while((await status()).status==='running')await new Promise(r=>setTimeout(r,3000));
 }catch(e){out.textContent='Помилка: '+e.message;}
 finally{busy=false;run.disabled=false;status().catch(()=>{});}
}
run.addEventListener('click',()=>start(false));retry.addEventListener('click',()=>start(true));
async function resume(){try{if((await status()).status==='running')setTimeout(resume,3000);}catch(e){}}
resume();
})();
</script>'''+'</body>',1)

s = s.replace('</body>', """\n<script>\n(function(){\n const $=id=>document.getElementById(id);\n const run=$('afterCallRun'),retry=$('afterCallRetry'),status=$('afterCallStatus');\n let busy=false;\n function render(d){\n  status.textContent=d.message||d.status||'';\n  const rows=d.rows||[];\n  $('afterCallResults').innerHTML=rows.length\n   ? '<h3>Результати за датами</h3>'+rows.map(x=>'<p><strong>'+x.date.split('-').reverse().join('.')+'</strong> — погодились залишити відгук: <strong>'+x.agreed+'</strong>, справді залишили відгук: <strong>'+x.left+'</strong></p>').join('')+\n     '<p style=\"border-top:1px solid #dbe3ee;padding-top:10px\"><strong>Разом:</strong> погодились — '+(d.agreed||0)+', справді залишили — '+(d.left||0)+'</p>'\n   : '';\n  const problems=[...(d.failed||[]),...(d.unknown||[])];\n  $('afterCallFailures').innerHTML=problems.length\n   ? '<h3>Магазини, які не вдалося перевірити</h3>'+problems.map(x=>'<p>'+String(x.name).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]))+' — '+String(x.error).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]))+'</p>').join('')\n   : '';\n  const diag=d.diagnostics||{}, src=diag.source||{}, esc=v=>String(v??'—').replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]));\n  const table=(rows)=>'<table style=\"border-collapse:collapse;width:100%;margin:6px 0\"><tbody>'+rows+'</tbody></table>';\n  const labels=Object.entries(src.labels||{}).sort((a,b)=>b[1]-a[1]).map(([k,v])=>'<tr><td>'+esc(k)+'</td><td>'+v+'</td></tr>').join('');\n  const tabs=Object.entries(src.tabs||{}).map(([k,v])=>'<tr><td>'+esc(k)+'</td><td>'+v+'</td></tr>').join('');
  const colRows=Object.entries(src.column_labels||{}).map(([k,v])=>'<tr><td>'+esc(k)+'</td><td>'+v+'</td></tr>').join('');
  const colNonempty=Object.entries(src.column_nonempty||{}).map(([k,v])=>'<tr><td>'+esc(k)+'</td><td>'+v+'</td><td>'+((src.column_other||{})[k]||0)+'</td></tr>').join('');\n  const shops=(src.shops||[]).map(x=>'<tr><td>'+esc(x.name)+'</td><td>'+x.rows+'</td><td>'+x.agreed+'</td></tr>').join('');\n  const prom=Object.entries(diag.prom_by_shop||{}).map(([k,v])=>'<tr><td>'+esc(k)+'</td><td>'+v.reviews_seen+'</td><td>'+v.reviews_without_order_id+'</td></tr>').join('');\n  $('afterCallDiagnostics').innerHTML=d.diagnostics?'<details style=\"margin-top:16px\"><summary style=\"cursor:pointer;font-weight:600\">🔬 Діагностика джерела та зіставлення</summary><p><b>Таблиця «Відгуки 2026»</b></p><p>Прочитано рядків: '+(src.rows_seen||0)+'; дата в періоді: '+(src.in_period||0)+'; відібрано: '+(src.selected_rows||0)+'; некоректні дати: '+(src.invalid_date||0)+'; поза періодом: '+(src.outside_period||0)+'; без номера магазину/замовлення: '+(src.missing_identity||0)+'; виключені магазини: '+(src.excluded_shop_rows||0)+'</p><b>Мітки в колонці I (як зараз читає процес)</b>'+table(labels)+'<b>Перевірка колонок I–L (знайдені стандартні мітки)</b>'+table(colRows)+'<b>Непорожні клітинки I–L (колонка / непорожні / інші значення)</b>'+table(colNonempty)+'<b>Рядки за вкладками</b>'+table(tabs)+'<b>За магазинами (рядки / «так»)</b>'+table(shops)+'<b>Prom: перевірено відгуків / без ID замовлення</b>'+table(prom)+'</details>':'';\n  retry.disabled=busy||!problems.length;\n }\n async function getStatus(){const d=await jf('/api/call-reviews/after-call/status',{cache:'no-store'});render(d);return d;}\n async function poll(runId){\n  const deadline=Date.now()+900000;\n  while(Date.now()<deadline){\n   await new Promise(resolve=>setTimeout(resolve,2500));\n   const d=await getStatus();\n   if(d.run_id===runId&&d.status!=='running')return;\n  }\n  throw Error('Перевірка триває довше очікуваного. Можна оновити сторінку — стан процесу збережеться на сервері.');\n }\n async function start(isRetry){\n  if(busy)return;\n  const since=$('afterCallSince').value,until=$('afterCallUntil').value;\n  if(!isRetry&&(!since||!until||since>until)){status.textContent='❌ Оберіть коректний діапазон дат.';return;}\n  busy=true;run.disabled=retry.disabled=true;\n  try{\n   const response=await fetch('/api/call-reviews/after-call/'+(isRetry?'retry':'start'),{method:'POST',headers:{'Content-Type':'application/json'},body:isRetry?'{}':JSON.stringify({since,until})});\n   const data=await response.json();\n   if(!response.ok||data.status!=='started')throw Error(data.error||data.message||'Не вдалося запустити перевірку');\n   await poll(data.run_id);\n  }catch(e){status.textContent='❌ '+e.message;}\n  finally{busy=false;run.disabled=false;getStatus().catch(()=>{});}\n }\n run.addEventListener('click',()=>start(false));retry.addEventListener('click',()=>start(true));\n async function resume(){try{const d=await getStatus();if(d.status==='running'){busy=true;run.disabled=retry.disabled=true;await poll(d.run_id);busy=false;run.disabled=false;await getStatus();}}catch(e){busy=false;run.disabled=false;status.textContent='❌ '+e.message;}}\n resume();\n})();\n</script>""" + '</body>', 1)


# Curated complementary products: dedicated search and boss-only Excel import.
if 'data-view="upsell"' not in s:
    _database_anchor = '<div class="sub" data-view="scripts">💬 Скрипти</div>'
    if s.count(_database_anchor) != 1:
        raise SystemExit('Upsell: database navigation anchor missing or ambiguous')
    s = s.replace(_database_anchor, _database_anchor + '<div class="sub" data-view="upsell">🧩 Супутні</div>', 1)
if 'id="upsell"' not in s:
    upsell_html = """<section class="view" id="upsell">
<div class="pagehead"><div class="pageicon">🧩</div><div><h2>Супутні товари</h2><p>Каталог ручного підбору: основний товар та його повні пари.</p></div></div>
<div class="card"><div id="upsellCatalogueInfo" class="status">Перевіряємо каталог…</div><p id="upsellReadOnly" style="color:#64748b"></p>
<div id="upsellAdmin" hidden style="background:#f2f7ff;border:1px solid #d5e4f7;border-radius:12px;padding:16px;margin:14px 0">
<h3 style="margin-top:0">📥 Завантажити Excel-файл</h3><p>Виберіть .xlsx із аркушем «Повні пари». Сайт перевірить структуру й покаже попередній перегляд. Старий каталог заміниться лише після підтвердження.</p>
<input id="upsellFile" type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet">
<div id="upsellPreview" style="margin-top:12px"></div>
<button class="run" id="upsellImport" type="button" hidden>Підтвердити повне оновлення</button>
</div><div class="status" id="upsellStatus">Готово.</div></div>
<div class="card"><h3>🔎 Знайти основний товар</h3><input id="upsellSearch" type="search" placeholder="Введіть назву або артикул…" style="width:100%;max-width:650px;padding:12px;border:1px solid #ccd9e9;border-radius:10px;font:inherit"><div id="upsellSearchResults" style="margin-top:12px"></div><div id="upsellItem"></div></div>
</section>"""
    s = s.replace('</main>', upsell_html + '</main>', 1)
if 'src="upsell.js"' not in s:
    s = s.replace('</body>', '<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script><script src="upsell.js?v=1"></script></body>', 1)

s = s.replace('</body>', r'''<script>
(function(){
 const $=id=>document.getElementById(id), run=$('promoUsageRun'), status=$('promoUsageStatus'), progress=$('promoUsageProgress'), results=$('promoUsageResults');
 if(!run)return;
 let busy=false;
 const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const num=v=>Number(v||0).toLocaleString('uk-UA',{maximumFractionDigits:2});
 const money=v=>num(v)+' грн';
 function table(title,category,shops,aggregate){
  const values=aggregate?.[category]||{}, total=aggregate?.totals?.[category]||{};
  const rows=shops.map(shop=>{
   const x=values[shop.id]||{};
   return '<tr><td>'+esc(shop.name)+'</td><td>'+num(x.offered)+'</td><td>'+num(x.used)+'</td><td>'+money(x.offered_amount)+'</td><td>'+money(x.used_amount)+'</td>'+(x.amount_missing?'<td>'+num(x.amount_missing)+'</td>':'<td>0</td>')+'</tr>';
  }).join('');
  return '<h3 style="margin:22px 0 10px">'+title+'</h3><div style="overflow:auto"><table style="width:100%;border-collapse:collapse;background:#fff;font-size:13px"><thead><tr>'+['Магазин','Надано, шт.','Використано, шт.','Сума наданих','Сума використаних','Без суми'].map(x=>'<th style="text-align:left;padding:10px;border-bottom:2px solid #dce6f3;white-space:nowrap">'+x+'</th>').join('')+'</tr></thead><tbody>'+rows+'<tr style="font-weight:800;background:#f1f6ff"><td>РАЗОМ</td><td>'+num(total.offered)+'</td><td>'+num(total.used)+'</td><td>'+money(total.offered_amount)+'</td><td>'+money(total.used_amount)+'</td><td>'+num(total.amount_missing)+'</td></tr></tbody></table></div>';
 }
 function render(d){
  if(!d.aggregate)return;
  const shops=d.shops||[];
  results.innerHTML='<p><b>Період дати старту:</b> '+esc(d.since)+' — '+esc(d.until)+'</p>'+table('⭐ Негативні відгуки','negative',shops,d.aggregate)+table('🛠️ Техвідділ','tech',shops,d.aggregate);
  if(d.amount_missing)results.innerHTML+='<p style="color:#9a6418">⚠️ Для '+num(d.amount_missing)+' промокодів не вдалося визначити суму знижки з опису. Їх кількість врахована, сума — ні.</p>';
  if(d.unknown_count)results.innerHTML+='<details style="margin-top:14px"><summary>Акції, які не потрапили до двох категорій: '+num(d.unknown_count)+'</summary><ul>'+((d.unknown_examples||[]).map(x=>'<li>'+esc(x.shop)+': '+esc(x.title)+'</li>').join(''))+'</ul></details>';
  if((d.failed||[]).length)results.innerHTML+='<h3>Не вдалося перевірити</h3><ul>'+d.failed.map(x=>'<li>'+esc(x.name)+': '+esc(x.error)+'</li>').join('')+'</ul>';
 }
 async function getStatus(){const d=await jf('/api/temporary/promo-usage/status',{cache:'no-store'});if(d.status==='running'){status.textContent='⏳ '+(d.message||'Перевірка триває…');progress.textContent='Магазин '+(d.current||0)+' з '+(d.total||0);}else{status.textContent=(d.status==='success'?'✅ ':d.status==='partial'?'⚠️ ':d.status==='error'?'❌ ':'')+(d.message||'Готово до запуску.');progress.textContent=d.total?'Перевірено магазинів: '+d.current+' з '+d.total:'';render(d);}return d;}
 async function poll(runId){const deadline=Date.now()+20*60*1000;while(Date.now()<deadline){await new Promise(r=>setTimeout(r,3000));const s=await getStatus();if(s.run_id!==runId){if(s.status==='running'&&s.run_id){throw Error('На сервері змінився ID запуску. Попередній процес, імовірно, перервався після перезапуску Render. Натисніть кнопку ще раз.');}throw Error('Render втратив стан фонового підрахунку. Результат цього запуску не підтверджено — запустіть підрахунок повторно.');}if(s.status!=='running')return s;}throw Error('Час очікування перевищив 20 хвилин. Перевірте стан сервера та запустіть підрахунок повторно, якщо він не завершився.');}
 async function start(){if(busy)return;const since=$('promoUsageSince').value,until=$('promoUsageUntil').value;if(!since||!until||since>until){status.textContent='❌ Оберіть коректний період дат.';return;}busy=true;run.disabled=true;results.innerHTML='';status.textContent='⏳ Запускаємо перевірку активних магазинів…';try{const d=await jf('/api/temporary/promo-usage/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({since,until})});if(d.status!=='started')throw Error(d.message||'Не вдалося запустити');await poll(d.run_id);}catch(e){status.textContent='❌ '+e.message;}finally{busy=false;run.disabled=false;getStatus().catch(e=>{status.textContent='❌ Не вдалося оновити стан: '+e.message;run.disabled=false;});}}
 run.addEventListener('click',start);
 const now=new Date(),first=new Date(now.getFullYear(),now.getMonth(),1),iso=d=>{const y=d.getFullYear(),m=String(d.getMonth()+1).padStart(2,'0'),day=String(d.getDate()).padStart(2,'0');return y+'-'+m+'-'+day;};
 $('promoUsageSince').value=iso(first);$('promoUsageUntil').value=iso(now);
 (async()=>{try{const d=await getStatus();if(d.status==='running'&&d.run_id){busy=true;run.disabled=true;try{await poll(d.run_id);}catch(e){status.textContent='❌ '+e.message;}finally{busy=false;run.disabled=false;}}}catch(e){status.textContent='❌ '+e.message;run.disabled=false;}})();
})();
</script>''' + '</body>',1)


# Put the Render readiness control at the bottom of the page, not in the header.
if 'id="renderReadyFooter"' not in s:
    s = s.replace('</main>', '''<div id="renderReadyFooter" class="render-ready-footer">
  <button id="renderReadyButton" type="button" onclick="checkRenderReady()">🟡 Перевірити готовність Render</button>
  <p>Перевірка доступності сервера перед запуском важких процесів.</p>
</div>
</main>''', 1)

# Site-wide light/dark theme styles.
dark_theme_css = """<style id="site-theme-styles">
:root{color-scheme:light}
.theme-toggle{margin-left:auto;display:inline-flex;align-items:center;justify-content:center;gap:9px;min-width:148px;padding:11px 15px;border:1px solid #536985;border-radius:12px;background:#ffffff12;color:#f1f6ff;font:700 14px system-ui,sans-serif;cursor:pointer;transition:background .18s,border-color .18s}
.theme-toggle:hover{background:#ffffff20;border-color:#8da8ca}
.theme-toggle-icon{font-size:17px}
.render-ready-footer{display:flex;flex-direction:column;align-items:flex-start;gap:5px;margin:34px 0 0;padding:18px 20px;border:1px solid var(--line);border-radius:14px;background:var(--surface,#fff)}
.render-ready-footer button{border:1px solid #b9cbed;border-radius:10px;background:var(--blue-soft);color:var(--blue-dark);padding:11px 15px;font:700 14px system-ui,sans-serif;cursor:pointer}
.render-ready-footer button:disabled{opacity:.6;cursor:wait}
.render-ready-footer p{margin:0;color:var(--muted);font-size:12px}
body.dark-theme{color-scheme:dark;--surface:#182538;--blue-soft:#1d3555;--slate-soft:#263449;--line:#33445b;--muted:#a5b4c8;color:#e5edf7;background:#101a29}
body.dark-theme .layout,body.dark-theme main{background:#101a29}
body.dark-theme aside{background:#152235;border-color:#33445b}
body.dark-theme .home{background:#20334d;color:#e7effa}
body.dark-theme .navitem,body.dark-theme .sub,body.dark-theme .group-title{color:#d7e2f0}
body.dark-theme .active-menu{background:#203d63!important;color:#9bc2ff!important}
body.dark-theme .divider{background:#33445b}
body.dark-theme .section-label{color:#91a4bf}
body.dark-theme .pagehead h2,body.dark-theme h2,body.dark-theme h3,body.dark-theme h4{color:#e5edf7}
body.dark-theme .pagehead p,body.dark-theme p{color:#a8b7ca}
body.dark-theme .card,body.dark-theme .faq,body.dark-theme .empty,body.dark-theme .ot-intro,body.dark-theme .ot-summary,body.dark-theme .ot-item,body.dark-theme .home-shortcut,body.dark-theme .render-ready-footer{background:#182538;border-color:#33445b;color:#e5edf7;box-shadow:none}
body.dark-theme .faq-q,body.dark-theme .home-welcome{background:#20334d;color:#e5edf7}
body.dark-theme .faq-a,body.dark-theme .home-shortcut small,body.dark-theme .home-welcome p,body.dark-theme .ot-intro p,body.dark-theme .ot-tabs small{color:#a8b7ca}
body.dark-theme .pageicon,body.dark-theme .home-shortcut-icon,body.dark-theme .ot-icon{background:#263d5b;color:#b9d4ff}
body.dark-theme input,body.dark-theme select,body.dark-theme textarea,body.dark-theme .search,body.dark-theme .faq-search,body.dark-theme .ot-search,body.dark-theme .positive-date input,body.dark-theme .control select,body.dark-theme .control input{background:#101b2b!important;color:#e5edf7!important;border-color:#435671!important}
body.dark-theme input::placeholder,body.dark-theme textarea::placeholder{color:#8295af}
body.dark-theme label,body.dark-theme .control label,body.dark-theme .positive-date label,body.dark-theme .ot-search-label{color:#b8c7d9}
body.dark-theme table{color:#e5edf7;border-color:#3a4c64}
body.dark-theme th{background:#263950!important;color:#e5edf7!important}
body.dark-theme td{border-color:#33445b!important}
body.dark-theme tr:nth-child(even){background:#1d2b40}
body.dark-theme details,body.dark-theme summary{color:#e5edf7}
body.dark-theme .status{background:#22334a;color:#c4d2e4}
body.dark-theme .status.running{background:#18375b;color:#a9d0ff}
body.dark-theme .status.success{background:#173b32;color:#9be0c1}
body.dark-theme .status.error{background:#49252d;color:#ffb6bd}
body.dark-theme .status.busy{background:#49391f;color:#f5d28e}
body.dark-theme .copy{background:#203753;color:#a9cbff;border-color:#3e5c80}
body.dark-theme .ot-tabs button{background:#182538;color:#e5edf7;border-color:#33445b}
body.dark-theme .ot-tabs button.selected{background:#203d63;border-color:#4d8df2}
body.dark-theme .ot-progress{background:#2b3a50}
body.dark-theme .home-group-heading h3,body.dark-theme .home-shortcut strong{color:#e5edf7}
body.dark-theme .render-ready-footer button{background:#203d63;color:#b9d4ff;border-color:#45658e}
body.dark-theme [style*="background:#fff"],body.dark-theme [style*="background: #fff"],body.dark-theme [style*="background:white"]{background-color:#182538!important;color:#e5edf7!important;border-color:#33445b!important}
body.dark-theme pre,body.dark-theme code{background:#101b2b!important;color:#d7e6fa!important;border-color:#33445b!important}
body.dark-theme .modal,body.dark-theme [role="dialog"]{background:#182538!important;color:#e5edf7!important;border-color:#33445b!important}
body.dark-theme .run.secondary{background:#203d63!important;color:#c4dcff!important;border-color:#45658e!important}
body.dark-theme .run.neutral{background:#2a394d!important;color:#e0e9f4!important;border-color:#46566b!important}
body.dark-theme .run.outline{background:#1a2a40!important;color:#b9d4ff!important;border-color:#45658e!important}

/* Additional coverage for legacy knowledge-base blocks and dynamically rendered dashboards. */
body.dark-theme .view,body.dark-theme .view *{border-color:#33445b}
body.dark-theme .view{color:#e5edf7}
body.dark-theme .view [style*="background:#fff"],body.dark-theme .view [style*="background: #fff"],body.dark-theme .view [style*="background:white"],body.dark-theme .view [style*="background-color: rgb(255"],body.dark-theme .view div[style*="background"],body.dark-theme .view article[style*="background"],body.dark-theme .view section[style*="background"]{background-color:#182538!important;color:#e5edf7!important;border-color:#33445b!important;box-shadow:none!important}
body.dark-theme .view [style*="color:#"],body.dark-theme .view [style*="color: #"],body.dark-theme .view [style*="color:rgb("],body.dark-theme .view [style*="color: rgb("]{color:#d6e2f1!important}
body.dark-theme .view h1,body.dark-theme .view h2,body.dark-theme .view h3,body.dark-theme .view h4,body.dark-theme .view strong,body.dark-theme .view b,body.dark-theme .view label,body.dark-theme .view summary{color:#e5edf7!important}
body.dark-theme .view a{color:#9fc5ff}
body.dark-theme .view .script-card,body.dark-theme .view .script-block,body.dark-theme .view .script-item,body.dark-theme .view .call-script,body.dark-theme .view .refusal-card,body.dark-theme .view .rule-card,body.dark-theme .view .source-card,body.dark-theme .view .training-card,body.dark-theme .view .product-card,body.dark-theme .view .material-card,body.dark-theme .view .quick-nav,body.dark-theme .view .quick-navigation,body.dark-theme .view .dashboard-card,body.dark-theme .view .analytics-card,body.dark-theme .view .activity-item,body.dark-theme .view .log-item{background:#182538!important;color:#e5edf7!important;border-color:#33445b!important;box-shadow:none!important}
body.dark-theme .view .quick-nav a,body.dark-theme .view .quick-navigation a,body.dark-theme .view .quick-nav button,body.dark-theme .view .quick-navigation button{background:#203753!important;color:#c4dcff!important}
body.dark-theme #boss-dashboard table,body.dark-theme #bossDashboard table,body.dark-theme #boss-dashboard .analytics,body.dark-theme #bossDashboard .analytics{background:#182538!important;color:#e5edf7!important}
body.dark-theme #boss-dashboard tr:nth-child(odd),body.dark-theme #bossDashboard tr:nth-child(odd){background:#182538!important}
body.dark-theme #boss-dashboard tr:nth-child(even),body.dark-theme #bossDashboard tr:nth-child(even){background:#1d2b40!important}
body.dark-theme #boss-dashboard .activity-item:nth-child(even),body.dark-theme #bossDashboard .activity-item:nth-child(even),body.dark-theme #boss-dashboard .log-item:nth-child(even),body.dark-theme #bossDashboard .log-item:nth-child(even){background:#1d2b40!important;color:#e5edf7!important}
body.dark-theme #boss-dashboard .activity-item,body.dark-theme #bossDashboard .activity-item,body.dark-theme #boss-dashboard .log-item,body.dark-theme #bossDashboard .log-item{color:#e5edf7!important}
body.dark-theme .view button:not(.run):not(.theme-toggle):not(.copy){color:#e5edf7}

/* Sidebar: explicitly restore light-theme navigation text after leaving dark mode. */
body:not(.dark-theme) .layout>aside,
body:not(.dark-theme) .layout>aside .home,
body:not(.dark-theme) .layout>aside .navitem,
body:not(.dark-theme) .layout>aside .sub,
body:not(.dark-theme) .layout>aside .group-title{color:#1b2b43!important}
body:not(.dark-theme) .layout>aside .section-label{color:#8193ad!important}
body:not(.dark-theme) .layout>aside .active-menu{color:#075de7!important}
/* Global light-theme text recovery for dynamically rendered section content. */
body:not(.dark-theme) .view :is(h1,h2,h3,h4,h5,h6,p,span,strong,b,em,label,small,li,dt,dd,td,th,summary,legend,figcaption,blockquote){color:#1b2b43!important}
body:not(.dark-theme) .view :is(button,a,button *,a *,input,select,textarea,svg,[role="button"],.run,.status,.badge,.tag,.pill){color:inherit!important}
body:not(.dark-theme) .view :is(p,small,figcaption,.muted,.description,.subtitle,.hint,.help-text){color:#64748b!important}
body:not(.dark-theme) .view a{color:#1d4ed8!important}
/* Explicit light-theme heading colors: prevent dark-mode white headings from leaking after a theme switch. */
body:not(.dark-theme) .view h1,
body:not(.dark-theme) .view h2,
body:not(.dark-theme) .view h3,
body:not(.dark-theme) .view h4,
body:not(.dark-theme) .view .pagehead h2,
body:not(.dark-theme) .view .home-group-heading h3,
body:not(.dark-theme) .view .home-shortcut strong,
body:not(.dark-theme) .view strong,
body:not(.dark-theme) .view b,
body:not(.dark-theme) .brand h1,
body:not(.dark-theme) .group-title{color:#1b2b43!important}
body:not(.dark-theme) .section-label{color:#8193ad!important}
body:not(.dark-theme) .view .pagehead p,
body:not(.dark-theme) .view .home-group-heading p{color:#7184a2!important}
/* Final dark-theme corrections for call scripts and call-training intro. */
body.dark-theme .call-page-nav{background:#182538!important;background-image:none!important;border-color:#33445b!important;color:#e5edf7!important;box-shadow:none!important}
body.dark-theme .call-page-nav .call-nav-title{color:#e5edf7!important}
body.dark-theme .call-page-nav .call-nav-btn{background:#203753!important;background-image:none!important;color:#d9e7fa!important;border-color:#405875!important}
body.dark-theme .call-page-nav .call-nav-btn:hover{background:#294767!important;color:#fff!important}
body.dark-theme #callTrainingApp .ct-intro{background:#182538!important;background-image:none!important;border-color:#33445b!important;color:#e5edf7!important;box-shadow:none!important}
body.dark-theme #callTrainingApp .ct-intro-icon{background:#263d5b!important;background-image:none!important;color:#d9e7fa!important}
body.dark-theme #callTrainingApp .ct-intro h3{color:#e5edf7!important}
body.dark-theme #callTrainingApp .ct-intro p{color:#a8b7ca!important}
body.dark-theme #callTrainingApp .ct-import{background:#182538!important;background-image:none!important;border-color:#33445b!important}
body.dark-theme #callTrainingApp .ct-import strong{color:#d9e7fa!important}
/* Explicit theme palettes for remaining shared interface components. */
body.dark-theme .top .brand h1{color:#e5edf7!important}
body.dark-theme .top .brand p{color:#a5b4c8!important}
body:not(.dark-theme) .top .brand h1{color:#1b2b43!important}
body:not(.dark-theme) .top .brand p{color:#7184a2!important}

body.dark-theme #taskBoardApp .task-deadline-presets button{background:#203753!important;color:#c4dcff!important;border-color:#405875!important}
body.dark-theme #taskBoardApp .task-deadline-presets button:hover{background:#294767!important;color:#fff!important}

body.dark-theme #quickRequestsApp .qr-tabs button{background:#1d2b40!important;color:#d7e2f0!important;border-color:#405875!important}
body.dark-theme #quickRequestsApp .qr-tabs button.selected{background:#203b60!important;color:#b9d4ff!important;border-color:#5b91e8!important}
body.dark-theme #quickRequestsApp .qr-panel{background:#182538!important;color:#e5edf7!important;border-color:#33445b!important;box-shadow:none!important}
body.dark-theme #quickRequestsApp .qr-grid label{color:#d7e2f0!important}
body.dark-theme #quickRequestsApp .qr-grid input,
body.dark-theme #quickRequestsApp .qr-grid select,
body.dark-theme #quickRequestsApp .qr-grid textarea{background:#101d2e!important;color:#e5edf7!important;border-color:#405875!important}
body.dark-theme #quickRequestsApp .qr-grid input::placeholder,
body.dark-theme #quickRequestsApp .qr-grid textarea::placeholder{color:#8296b0!important;opacity:1!important}
body.dark-theme #quickRequestsApp .qr-note{background:#203753!important;color:#c4d7ef!important}
body.dark-theme #quickRequestsApp .qr-remember,
body.dark-theme #quickRequestsApp #qr-status{color:#a5b4c8!important}
body:not(.dark-theme) #quickRequestsApp .qr-grid input::placeholder,
body:not(.dark-theme) #quickRequestsApp .qr-grid textarea::placeholder{color:#8494a8!important;opacity:1!important}

body.dark-theme #refusalContent .refusal-nav,
body.dark-theme #refusalContent .refusal-card,
body.dark-theme #refusalContent .refusal-step,
body.dark-theme #refusalContent .refusal-reason,
body.dark-theme #refusalContent .refusal-note,
body.dark-theme #refusalContent .refusal-how,
body.dark-theme #refusalContent .refusal-stage{background:#182538!important;color:#e5edf7!important;border-color:#33445b!important;box-shadow:none!important}
body.dark-theme #refusalContent .refusal-nav a{background:#203753!important;color:#c4dcff!important;border-color:#405875!important}
/* Script headings in the refusal workflow: override their legacy light header strips. */
body.dark-theme #refusalContent :is(h1,h2,h3,h4,h5,h6,.refusal-section-title,[class*="script-title"],[class*="script-heading"],[class*="section-heading"]){
 background-color:#203753!important;
 background-image:none!important;
 color:#e5edf7!important;
 border-color:#405875!important;
}
body.dark-theme #refusalContent .refusal-section-title,
body.dark-theme #refusalContent h3,
body.dark-theme #refusalContent strong,
body.dark-theme #refusalContent b{color:#e5edf7!important}
body.dark-theme #refusalContent p,
body.dark-theme #refusalContent .refusal-step-body,
body.dark-theme #refusalContent .refusal-stage div{color:#c3d0e0!important}
body.dark-theme #refusalContent a{color:#9fc5ff!important}

body.dark-theme #scripts .scripts-folders,
body.dark-theme #scripts .scripts-content,
body.dark-theme #scripts .script-card,
body.dark-theme #scripts .call-cell,
body.dark-theme #scripts .call-group,
body.dark-theme #scripts .call-common{background:#182538!important;color:#e5edf7!important;border-color:#33445b!important;box-shadow:none!important}
body.dark-theme #scripts .script-folder{background:transparent!important;color:#c4d3e5!important}
body.dark-theme #scripts .script-folder.selected{background:#203b60!important;color:#b9d4ff!important}
body.dark-theme #scripts .scripts-content-head{border-color:#33445b!important}
body.dark-theme #scripts .scripts-content-head h3,
body.dark-theme #scripts .script-card-head strong,
body.dark-theme #scripts .call-nav-title,
body.dark-theme #scripts .call-section-title{color:#e5edf7!important}
body.dark-theme #scripts .script-card-head,
body.dark-theme #scripts .script-num,
body.dark-theme #scripts .call-section .call-cell{background:#203753!important;color:#c4dcff!important;border-color:#405875!important}
body.dark-theme #scripts .script-text,
body.dark-theme #scripts .call-cell-text,
body.dark-theme #scripts .call-script-body,
body.dark-theme #scripts .call-common{color:#d1dceb!important}
body.dark-theme #scripts .scripts-content-head p,
body.dark-theme #scripts .script-category-label,
body.dark-theme #scripts .script-total,
body.dark-theme #scripts .call-side-label,
body.dark-theme #scripts .call-detail-label{color:#a5b4c8!important}

body.dark-theme #techfaq .faq-search{background:#101d2e!important;color:#e5edf7!important;border-color:#405875!important}
body.dark-theme #techfaq .faq-search::placeholder{color:#8296b0!important;opacity:1!important}
body.dark-theme #techfaq .faq,
body.dark-theme #techfaq .faq-q,
body.dark-theme #techfaq .faq-a,
body.dark-theme #techfaq #faqList>div{background:#182538!important;color:#e5edf7!important;border-color:#33445b!important}
body.dark-theme #techfaq .faq-q{background:#203753!important;color:#e5edf7!important}
body.dark-theme #techfaq p,
body.dark-theme #techfaq span{color:#c3d0e0!important}

body.dark-theme #upsellItem>div,
body.dark-theme #upsellSearchResults>button{background:#182538!important;color:#e5edf7!important;border-color:#405875!important}
body.dark-theme #upsellItem h3,
body.dark-theme #upsellItem strong,
body.dark-theme #upsellSearchResults strong{color:#e5edf7!important}
body.dark-theme #upsellItem p,
body.dark-theme #upsellItem span,
body.dark-theme #upsellSearchResults small{color:#c3d0e0!important}
body.dark-theme #upsellItem a{color:#9fc5ff!important}
body.dark-theme #upsellItem img,
body.dark-theme #upsellSearchResults img{background:#101d2e!important}

body:not(.dark-theme) #refusalContent .refusal-nav,
body:not(.dark-theme) #refusalContent .refusal-card,
body:not(.dark-theme) #refusalContent .refusal-step,
body:not(.dark-theme) #refusalContent .refusal-reason,
body:not(.dark-theme) #refusalContent .refusal-note,
body:not(.dark-theme) #refusalContent .refusal-how,
body:not(.dark-theme) #refusalContent .refusal-stage{color:#1b2b43!important}
body:not(.dark-theme) #scripts .scripts-folders,
body:not(.dark-theme) #scripts .scripts-content,
body:not(.dark-theme) #scripts .script-card,
body:not(.dark-theme) #scripts .call-cell{color:#1b2b43!important}
body:not(.dark-theme) #quickRequestsApp .qr-panel{color:#1b2b43!important}
body:not(.dark-theme) #upsellItem{color:#1b2b43!important}
/* CSS-owned controls: keep their palette out of the inline dark-mode scanner. */
body:not(.dark-theme) .view input[type="date"],
body:not(.dark-theme) .view input[type="time"]{
 color-scheme:light!important;color:#1b2b43!important;background:#fff!important;border-color:#cbd9eb!important
}
body.dark-theme .view input[type="date"],
body.dark-theme .view input[type="time"]{
 color-scheme:dark!important;color:#e5edf7!important;background:#182538!important;border-color:#33445b!important
}
body:not(.dark-theme) .view .status{background:#f5f8fc!important;color:#506985!important}
body:not(.dark-theme) .view .status.running{background:#edf5ff!important;color:#1260d6!important}
body:not(.dark-theme) .view .status.success{background:#eaf8f1!important;color:#16704f!important}
body:not(.dark-theme) .view .status.error{background:#fff0f1!important;color:#b9323b!important}
body:not(.dark-theme) .view .status.busy{background:#fff7e8!important;color:#9a6418!important}
body.dark-theme .view .status{background:#1d2b40!important;color:#d7e2f0!important;border-color:#33445b!important}
body.dark-theme .view .status.running{background:#1d3555!important;color:#9bc2ff!important}
body.dark-theme .view .status.success{background:#173a32!important;color:#8de0b6!important}
body.dark-theme .view .status.error{background:#442b36!important;color:#ffb6c1!important}
body.dark-theme .view .status.busy{background:#423725!important;color:#f4cb83!important}
body:not(.dark-theme) #taskBoardApp .task-deadline-title,
body:not(.dark-theme) #taskBoardApp .task-form label{color:#1b2b43!important}
body.dark-theme #taskBoardApp .task-deadline-title,
body.dark-theme #taskBoardApp .task-form label{color:#e5edf7!important}
body:not(.dark-theme) #taskBoardApp .task-deadline-presets span,
body:not(.dark-theme) #taskBoardApp .task-meta,
body:not(.dark-theme) #taskBoardApp .task-muted{color:#7184a2!important}
body.dark-theme #taskBoardApp .task-deadline-presets span,
body.dark-theme #taskBoardApp .task-meta,
body.dark-theme #taskBoardApp .task-muted{color:#a5b4c8!important}
body:not(.dark-theme) #taskBoardApp .task-due{color:#2663b2!important}
body:not(.dark-theme) #taskBoardApp .task-due.task-overdue{color:#c02f43!important}
body:not(.dark-theme) #taskBoardApp .task-due.task-soon{color:#ad6500!important}
body.dark-theme #taskBoardApp .task-due{color:#9bc2ff!important}
body.dark-theme #taskBoardApp .task-due.task-overdue{color:#ff9eae!important}
body.dark-theme #taskBoardApp .task-due.task-soon{color:#f4cb83!important}
/* Explicit light palette for native calendar/time controls, task-board deadline fields and run statuses. */
body:not(.dark-theme) .view input[type="date],
body:not(.dark-theme) .view input[type="time"],
body:not(.dark-theme) #taskBoardApp input[type="date"],
body:not(.dark-theme) #taskBoardApp input[type="time"]{
 color-scheme:light!important;
 color:#1b2b43!important;
 background-color:#fff!important;
 border-color:#cbd9eb!important;
}
body:not(.dark-theme) #taskBoardApp .task-deadline-title,
body:not(.dark-theme) #taskBoardApp .task-form label,
body:not(.dark-theme) #taskBoardApp .task-deadline-fields label{color:#1b2b43!important}
body:not(.dark-theme) #taskBoardApp .task-deadline-presets span{color:#607896!important}
body:not(.dark-theme) #taskBoardApp .task-form,
body:not(.dark-theme) #taskBoardApp .task-card{color:#1b2b43!important;background:#fff!important;border-color:#dce6f3!important}
body:not(.dark-theme) #taskBoardApp .task-card h3,
body:not(.dark-theme) #taskBoardApp .task-archive summary{color:#1b2b43!important}
body:not(.dark-theme) #taskBoardApp .task-card p{color:#455b79!important}
body:not(.dark-theme) #taskBoardApp .task-due{color:#2663b2!important}
body:not(.dark-theme) #taskBoardApp .task-due.task-overdue{color:#c02f43!important}
body:not(.dark-theme) #taskBoardApp .task-due.task-soon{color:#ad6500!important}
body:not(.dark-theme) #taskBoardApp .task-deadline-presets button{background:#e9f1ff!important;color:#1453a5!important;border-color:#c9daf4!important}
body:not(.dark-theme) #taskBoardApp .task-secondary{background:#e9f1ff!important;color:#1453a5!important}

body:not(.dark-theme) #taskBoardApp .task-meta,
body:not(.dark-theme) #taskBoardApp .task-muted{color:#7184a2!important}
body:not(.dark-theme) .view .status,
body:not(.dark-theme) .view [role="status"]{color:#1b2b43!important}
body:not(.dark-theme) .view .status.running{color:#1453a5!important}
body:not(.dark-theme) .view .status.success{color:#176a43!important}
body:not(.dark-theme) .view .status.error{color:#b42335!important}
@media(max-width:900px){.theme-toggle{margin-left:auto;min-width:0;padding:10px 12px}.theme-toggle-label{display:none}}
</style>"""
if 'id="site-theme-styles"' not in s:
    s = s.replace('</head>', dark_theme_css + '</head>', 1)

theme_script = """<script>
(function(){
 const key='teh-site-theme';
 const button=document.getElementById('themeToggle');
 const savedStyles=new WeakMap();
 let observer=null,scanning=false;
 const lightColor=c=>{
  if(!c||c==='transparent'||c==='rgba(0, 0, 0, 0)')return false;
  const m=c.match(/rgba?\(([^)]+)\)/);if(!m)return false;
  const v=m[1].split(',').slice(0,3).map(x=>parseFloat(x.trim()));
  return v.length===3&&Math.min(...v)>205;
 };
 const darkText=c=>{
  const m=(c||'').match(/rgba?\(([^)]+)\)/);if(!m)return false;
  const v=m[1].split(',').slice(0,3).map(x=>parseFloat(x.trim()));
  return v.length===3&&(0.2126*v[0]+0.7152*v[1]+0.0722*v[2])<115;
 };
 function scan(root=document.body){
  if(scanning||!document.body.classList.contains('dark-theme'))return;
  scanning=true;
  const wasDark=true;document.body.classList.remove('dark-theme');
  const nodes=[];
  if(root.nodeType===1)nodes.push(root);
  if(root.querySelectorAll)nodes.push(...root.querySelectorAll('*'));
  for(const el of nodes){
   if(!el.isConnected||['SCRIPT','STYLE','LINK','META'].includes(el.tagName))continue;
   // Native date/time controls and operational statuses use explicit CSS in both themes.
   // Do not stamp temporary dark colors onto them as inline !important styles.
   if(el.matches('input[type="date"],input[type="time"],.view .status,#taskBoardApp .task-deadline-title,#taskBoardApp .task-form label,#taskBoardApp .task-deadline-presets span,#taskBoardApp .task-deadline-presets button,#taskBoardApp .task-due,#taskBoardApp .task-meta,#taskBoardApp .task-muted,.top .brand *,#quickRequestsApp *,#refusalContent *,#scripts .scripts-folders *,#scripts .scripts-content *,#scripts .call-cell *,#scripts .call-group *,#scripts .call-common *,#techfaq .faq-search,#techfaq .faq *,#upsellItem *,#upsellSearchResults *'))continue;
   let old=savedStyles.get(el);
   if(old){
    for(const prop of ['backgroundColor','color','borderColor']){
     const css=prop.replace(/[A-Z]/g,m=>'-'+m.toLowerCase()),v=old[prop];
     if(v[0])el.style.setProperty(css,v[0],v[1]);else el.style.removeProperty(css);
    }
   }else{
    old={backgroundColor:[el.style.getPropertyValue('background-color'),el.style.getPropertyPriority('background-color')],color:[el.style.getPropertyValue('color'),el.style.getPropertyPriority('color')],borderColor:[el.style.getPropertyValue('border-color'),el.style.getPropertyPriority('border-color')]};
    savedStyles.set(el,old);
   }
   const cs=getComputedStyle(el),bg=cs.backgroundColor,color=cs.color,border=cs.borderColor;
   if(lightColor(bg))el.style.setProperty('background-color','#182538','important');
   const purpleStars=el.tagName==='SPAN'&&/^★+$/.test((el.textContent||'').trim())&&/8b5cf6/i.test(el.getAttribute('style')||'');
   const flagControl=el.tagName==='LABEL'&&el.title==='Виключити з автоматичних відповідей';
   if(flagControl){const checked=!!el.querySelector('input[type=checkbox]:checked');el.style.setProperty('background-color',checked?'#563047':'#30445f','important');el.style.setProperty('border-color',checked?'#bd789e':'#607b9d','important');const flag=el.querySelector('span');if(flag){flag.style.setProperty('filter','none','important');flag.style.setProperty('opacity','1','important');}}
   if(darkText(color)&&!purpleStars)el.style.setProperty('color','#e5edf7','important');
   if(lightColor(border))el.style.setProperty('border-color','#33445b','important');
  }
  document.body.classList.add('dark-theme');
  scanning=false;
 }
 function restore(){
  if(observer){observer.disconnect();observer=null;}
  document.body.querySelectorAll('*').forEach(el=>{
   const old=savedStyles.get(el);if(!old)return;
   for(const prop of ['backgroundColor','color','borderColor']){
    const css=prop.replace(/[A-Z]/g,m=>'-'+m.toLowerCase()),v=old[prop];
    if(v[0])el.style.setProperty(css,v[0],v[1]);else el.style.removeProperty(css);
   }
   savedStyles.delete(el);
  });
 }
 function enableObserver(){
  if(observer)observer.disconnect();
  observer=new MutationObserver(records=>{
   for(const rec of records)for(const node of rec.addedNodes)if(node.nodeType===1)scan(node);
   for(const rec of records)if(rec.type==='attributes'&&rec.target!==document.body)scan(rec.target);
  });
  observer.observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['class']});
 }
 function apply(theme){
  const dark=theme==='dark';
  if(dark){
   document.body.classList.add('dark-theme');
   scan(document.body);
   enableObserver();
  }else{
   if(observer){observer.disconnect();observer=null;}
   document.body.classList.remove('dark-theme');
   restore();
  }
  document.documentElement.style.colorScheme=dark?'dark':'light';
  if(button){
   button.setAttribute('aria-pressed',String(dark));
   button.setAttribute('aria-label',dark?'Увімкнути світлу тему':'Увімкнути темну тему');
   const icon=button.querySelector('.theme-toggle-icon'),label=button.querySelector('.theme-toggle-label');
   if(icon)icon.textContent=dark?'☀️':'🌙';
   if(label)label.textContent=dark?'Світла тема':'Темна тема';
  }
 }
 let saved='light';try{saved=localStorage.getItem(key)==='dark'?'dark':'light';}catch(e){}
 apply(saved);
 if(button)button.addEventListener('click',function(){
  const next=document.body.classList.contains('dark-theme')?'light':'dark';
  apply(next);try{localStorage.setItem(key,next);}catch(e){}
 });
})();
</script>"""
if 'teh-site-theme' not in s:
    s = s.replace('</body>', theme_script + '</body>', 1)

p.write_text(s, encoding='utf-8')
print('Cloudflare frontend validated; training, database and role access views are ready.')
