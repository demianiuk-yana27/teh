(()=>{
let role=null;
function css(){const s=document.createElement('style');s.textContent=`.access-role{margin-left:12px;display:flex;align-items:center;gap:9px;color:#dbe6f5;font-size:13px}.access-role button{border:1px solid #ffffff42;background:#ffffff10;color:#fff;border-radius:9px;padding:7px 10px;cursor:pointer}.deny-overlay{position:fixed;inset:0;background:#07182fcc;z-index:99999;display:grid;place-items:center;padding:20px;overflow:auto}.deny-box{width:min(430px,94vw);background:#fff;border-radius:22px;padding:18px;text-align:center;box-shadow:0 24px 80px #0007}.deny-box img{display:block;width:min(300px,100%);height:auto;max-height:none;object-fit:contain;margin:0 auto 18px}.deny-box h2{font-size:27px;margin:8px 0 12px;color:#142746}.deny-box button{border:0;background:#1769f6;color:#fff;border-radius:10px;padding:11px 20px;font-weight:800;cursor:pointer}`;document.head.appendChild(s)}
function deny(){const o=document.createElement('div');o.className='deny-overlay';o.innerHTML=`<div class="deny-box"><img src="/police-cat.jpg" alt="Кіт-поліцейський"><h2>Стоп. Тобі сюди не можна(</h2><button>Добре 😿</button></div>`;o.onclick=e=>{if(e.target===o||e.target.tagName==='BUTTON')o.remove()};document.body.appendChild(o)}
async function init(){css();try{const r=await fetch('/auth/me',{credentials:'same-origin'});if(!r.ok){location.href='/login.html';return}const d=await r.json();if(!d.authenticated){location.href='/login.html';return}role=d.role}catch(_){location.href='/login.html';return}const top=document.querySelector('.top');if(top){const box=document.createElement('div');box.className='access-role';box.innerHTML=`<span>${role==='boss'?'👑 Крутий бос':'👤 Менеджер'}</span><button>Вийти</button>`;box.querySelector('button').onclick=async()=>{await fetch('/auth/logout',{method:'POST',credentials:'same-origin'});location.href='/login.html'};top.appendChild(box)}if(role==='manager'){
 // Process buttons are blocked in the UI; the middleware independently
 // rejects all write requests, including draft/template saves.
 document.addEventListener('click',e=>{
  const b=e.target.closest('.run');
  if(!b)return;
  e.preventDefault();e.stopPropagation();e.stopImmediatePropagation();deny();
 },true);
 document.addEventListener('submit',e=>{
  e.preventDefault();e.stopPropagation();e.stopImmediatePropagation();deny();
 },true);
 // Inputs remain readable/selectable but cannot be edited by managers.
 document.querySelectorAll('input,textarea,select').forEach(el=>{
  el.readOnly = el.tagName==='INPUT' || el.tagName==='TEXTAREA';
  el.disabled = el.tagName==='SELECT' || el.type==='checkbox' || el.type==='radio' || el.type==='date';
  el.setAttribute('aria-readonly','true');
 });
}}}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();