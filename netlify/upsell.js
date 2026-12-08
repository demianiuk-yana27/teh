(()=>{
const $=id=>document.getElementById(id);
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money=v=>v===null||v===undefined||v===""?"—":Number(v).toLocaleString("uk-UA",{minimumFractionDigits:0,maximumFractionDigits:2})+" грн";
const state={rows:[],uploadId:null,busy:false,role:null};
function status(message,type="info"){const el=$("upsellStatus");if(el){el.textContent=message;el.className="status "+(type==="error"?"error":type==="success"?"success":type==="running"?"running":"")}}
async function api(url,options={}){const r=await fetch(url,{...options,credentials:"same-origin",cache:"no-store"});const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.message||"HTTP "+r.status);return d}
function setBusy(value){state.busy=value;["upsellFile","upsellImport"].forEach(id=>{const el=$(id);if(el)el.disabled=value});}
function clean(v){return String(v??"").trim()}
function parseWorkbook(file){
 if(!window.XLSX)throw Error("Не завантажилася бібліотека читання Excel. Оновіть сторінку та спробуйте ще раз.");
 return file.arrayBuffer().then(buffer=>{
  const wb=XLSX.read(buffer,{type:"array",cellText:true,cellDates:false});
  const ws=wb.Sheets["Повні пари"];
  if(!ws)throw Error("У файлі немає аркуша «Повні пари».");
  const raw=XLSX.utils.sheet_to_json(ws,{defval:"",raw:false});
  if(!raw.length)throw Error("Аркуш «Повні пари» порожній.");
  const required=["Артикул основного","Артикул супутнього","Основний товар","Супутній товар","URL фото супутнього","URL супутнього","Собівартість супутнього, грн","URL фото основного","URL основного","Собівартість основного, грн"];
  const headers=Object.keys(raw[0]||{});
  const missing=required.filter(x=>!headers.includes(x));
  if(missing.length)throw Error("Не знайдено заголовки: "+missing.join(", "));
  const rows=[];
  raw.forEach((r,i)=>{
   if(!Object.values(r).some(v=>clean(v)))return;
   const primary=clean(r["Артикул основного"]),related=clean(r["Артикул супутнього"]);
   if(!primary||!related)throw Error("У рядку Excel "+(i+2)+" відсутній артикул основного або супутнього товару. Імпорт зупинено.");
   const cost1=clean(r["Собівартість супутнього, грн"]),cost2=clean(r["Собівартість основного, грн"]);
   const parseCost=(v,label)=>{
    if(!v)return null;
    // Excel may return either a numeric value or a locale-formatted string:
    // 2038.05, 2038,05, 2,038.05, 2.038,05, or 2 038,05.
    let normalized=String(v).trim().replace(/[\s\u00A0\u202F]/g,"").replace(/[^0-9,.-]/g,"");
    const comma=normalized.lastIndexOf(","), dot=normalized.lastIndexOf(".");
    if(comma>=0&&dot>=0){
     const decimal=comma>dot?",":".";
     const thousands=decimal===","?".":",";
     normalized=normalized.split(thousands).join("");
     if(decimal===",")normalized=normalized.replace(",",".");
    }else if(comma>=0){
     // A single comma is the decimal separator; repeated groups of 3 are thousands.
     const parts=normalized.split(",");
     normalized=parts.length>2&&parts.slice(1).every(x=>x.length===3)?parts.join(""):parts.join(".");
    }else if((normalized.match(/\./g)||[]).length>1){
     const parts=normalized.split(".");
     normalized=parts.slice(1).every(x=>x.length===3)?parts.join(""):parts.slice(0,-1).join("")+"."+parts.at(-1);
    }
    const n=Number(normalized);
    if(!Number.isFinite(n))throw Error("Некоректна собівартість («"+label+"») у рядку Excel "+(i+2)+": «"+v+"».");
    return n;
   };
   rows.push({
    primary_sku:primary,related_sku:related,
    offer_queue:clean(r["Черга пропозиції"]),
    cell_order:clean(r["Порядок у клітинці"]),
    primary_title:clean(r["Основний товар"]),related_title:clean(r["Супутній товар"]),
    related_photo:clean(r["URL фото супутнього"]),related_url:clean(r["URL супутнього"]),
    related_cost:parseCost(cost1,"супутнього"),related_stock:clean(r["Наявність супутнього"]),
    primary_photo:clean(r["URL фото основного"]),primary_url:clean(r["URL основного"]),
    primary_cost:parseCost(cost2,"основного")
   });
  });
  if(!rows.length)throw Error("Не знайдено жодної повної пари.");
  return rows;
 });
}
function preview(rows){
 const products=new Set(rows.map(x=>x.primary_sku));
 const noPhoto=rows.filter(x=>!x.related_photo).length;
 const noUrl=rows.filter(x=>!x.related_url).length;
 const primaryMissing=rows.filter(x=>!x.primary_photo||!x.primary_url).length;
 $("upsellPreview").innerHTML=
  '<div style="display:flex;flex-wrap:wrap;gap:12px;margin:12px 0">'+
  [['Основних товарів',products.size],['Повних пар',rows.length],['Без фото супутнього',noPhoto],['Без посилання супутнього',noUrl],['Основних товарів із неповними посиланнями/фото',primaryMissing]].map(([k,v])=>'<div style="background:#f1f6fd;border:1px solid #dce7f5;border-radius:10px;padding:12px;min-width:145px"><small>'+esc(k)+'</small><div style="font-size:23px;font-weight:800">'+v+'</div></div>').join('')+'</div>'+
  '<p>Буде замінено весь попередній каталог супутніх товарів. Інші розділи сайту не змінюються.</p>'+
  '<p style="font-size:13px;color:#64748b">Перші рядки для перевірки:</p>'+
  '<div style="overflow:auto"><table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr><th>Основний товар</th><th>Артикул</th><th>Супутній товар</th><th>Артикул</th></tr></thead><tbody>'+
  rows.slice(0,5).map(x=>'<tr><td>'+esc(x.primary_title)+'</td><td>'+esc(x.primary_sku)+'</td><td>'+esc(x.related_title)+'</td><td>'+esc(x.related_sku)+'</td></tr>').join('')+'</tbody></table></div>';
 $("upsellImport").hidden=false;
}
async function importFile(){
 const file=$("upsellFile").files?.[0];if(!file){status("Спочатку виберіть Excel-файл.","error");return}
 if(!/\.xlsx$/i.test(file.name)){status("Потрібен файл Excel у форматі .xlsx.","error");return}
 setBusy(true);$("upsellPreview").replaceChildren();$("upsellImport").hidden=true;
 try{
  const rows=await parseWorkbook(file);state.rows=rows;preview(rows);
  status("Файл перевірено. Перегляньте кількість товарів і пар, а потім підтвердьте повну заміну.","success");
 }catch(e){state.rows=[];status(e.message,"error")}
 finally{setBusy(false)}
}
async function confirmImport(){
 if(!state.rows.length||state.busy)return;
 const products=new Set(state.rows.map(x=>x.primary_sku)).size;
 if(!confirm("ПОВНЕ ОНОВЛЕННЯ КАТАЛОГУ\n\nОсновних товарів: "+products+"\nПовних пар: "+state.rows.length+"\n\nПопередній каталог буде повністю замінено. Продовжити?"))return;
 setBusy(true);state.uploadId=crypto.randomUUID().replace(/-/g,"");
 try{
  for(let i=0;i<state.rows.length;i+=100){
   const chunk=state.rows.slice(i,i+100);
   await api("/upsell/import/chunk",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({upload_id:state.uploadId,start_index:i,rows:chunk})});
   status("Завантажуємо файл на сайт: "+Math.min(i+chunk.length,state.rows.length)+" із "+state.rows.length+" пар…","running");
  }
  status("Файл завантажено. Перевіряємо цілісність і замінюємо каталог…","running");
  const result=await api("/upsell/import/commit",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({upload_id:state.uploadId,expected_rows:state.rows.length})});
  status("✅ "+result.message+" Основних товарів: "+result.products+". Повних пар: "+result.pairs+".","success");
  state.rows=[];$("upsellFile").value="";$("upsellPreview").replaceChildren();$("upsellImport").hidden=true;
  await searchProducts();
 }catch(e){status("❌ "+e.message+" Попередній каталог залишився без змін. Можна повторити імпорт.","error")}
 finally{setBusy(false)}
}
function renderSearch(items){
 const box=$("upsellSearchResults");box.replaceChildren();
 if(!items.length){box.textContent="Нічого не знайдено.";return}
 for(const item of items){
  const b=document.createElement("button");b.type="button";b.style.cssText="display:flex;align-items:center;gap:12px;width:100%;text-align:left;padding:12px;border:1px solid #dce6f3;border-radius:10px;background:#fff;margin:6px 0;cursor:pointer";
  if(item.photo){const img=document.createElement("img");img.src=item.photo;img.alt="";img.loading="lazy";img.style.cssText="width:58px;height:58px;object-fit:contain;border-radius:8px;background:#f5f7fb";b.append(img)}
  const text=document.createElement("span");text.innerHTML="<strong>"+esc(item.title||"Без назви")+"</strong><br><small>Артикул: "+esc(item.sku)+" · Супутніх товарів: "+item.related_count+"</small>";b.append(text);b.addEventListener("click",()=>loadItem(item.sku));box.append(b);
 }
}
async function searchProducts(){
 const q=clean($("upsellSearch").value);
 try{
  const d=await api("/upsell/search?q="+encodeURIComponent(q));
  renderSearch(d.items||[]);
  const hint=$("upsellSearchHint");
  if(hint)hint.textContent=q
   ? "Результати пошуку за назвою або артикулом."
   : "Показано перші "+(d.items||[]).length+" товарів каталогу. Введіть назву або артикул, щоб звузити пошук.";
 }catch(e){status(e.message,"error")}
}
async function loadItem(sku){
 try{
  const d=await api("/upsell/item?sku="+encodeURIComponent(sku)),p=d.primary,box=$("upsellItem");box.replaceChildren();
  const primary=document.createElement("div");primary.style.cssText="display:flex;gap:18px;align-items:flex-start;padding:18px;background:#f4f8ff;border:1px solid #d7e5f8;border-radius:14px;margin:14px 0";
  if(p.photo){const img=document.createElement("img");img.src=p.photo;img.alt=p.title||"";img.loading="lazy";img.style.cssText="width:130px;height:130px;object-fit:contain;background:white;border-radius:10px";primary.append(img)}
  const info=document.createElement("div");info.innerHTML="<h3 style='margin:0 0 8px'>"+esc(p.title)+"</h3><p>Артикул: <strong>"+esc(p.sku)+"</strong></p><p>Собівартість: <strong>"+money(p.cost)+"</strong></p>"+(p.url?'<a href="'+esc(p.url)+'" target="_blank" rel="noopener">Відкрити товар ↗</a>':'<span>Посилання відсутнє</span>');primary.append(info);
  box.append(primary);
  const heading=document.createElement("h3");heading.textContent="Супутні товари ("+(d.related||[]).length+")";box.append(heading);
  for(const r of d.related||[]){
   const card=document.createElement("div");card.style.cssText="display:flex;gap:16px;align-items:flex-start;background:white;border:1px solid #dce6f3;border-radius:12px;padding:14px;margin:10px 0";
   if(r.photo){const img=document.createElement("img");img.src=r.photo;img.alt=r.title||"";img.loading="lazy";img.style.cssText="width:105px;height:105px;object-fit:contain;background:#f5f7fb;border-radius:9px";card.append(img)}
   const body=document.createElement("div");body.innerHTML="<strong>"+esc(r.title)+"</strong><p>Артикул: <strong>"+esc(r.sku)+"</strong></p><p>Собівартість: <strong>"+money(r.cost)+"</strong></p><p>Наявність: "+esc(r.stock||"—")+"</p>"+(r.url?'<a href="'+esc(r.url)+'" target="_blank" rel="noopener">Відкрити товар ↗</a>':'<span>Посилання відсутнє</span>');card.append(body);box.append(card);
  }
 }catch(e){status(e.message,"error")}
}
async function init(){
 try{const auth=await api("/auth/me");state.role=auth.role;
  if(state.role!=="boss"){$("upsellAdmin").hidden=true;$("upsellReadOnly").textContent="Перегляд каталогу доступний. Завантаження та повне оновлення — лише для керівника."}
  else $("upsellAdmin").hidden=false;
  const count=await api("/upsell/stats");
  $("upsellCatalogueInfo").textContent=count.pairs?"У каталозі "+count.products+" основних товарів і "+count.pairs+" повних пар.":"Каталог поки порожній — завантажте Excel-файл.";
 }catch(e){$("upsellCatalogueInfo").textContent="Каталог поки не завантажено або база даних недоступна: "+e.message}
}
$("upsellFile")?.addEventListener("change",importFile);
$("upsellImport")?.addEventListener("click",confirmImport);
$("upsellSearch")?.addEventListener("input",()=>{clearTimeout(window.__upsellSearchTimer);window.__upsellSearchTimer=setTimeout(searchProducts,250)});
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",()=>{init().then(searchProducts)});else init().then(searchProducts);
})();