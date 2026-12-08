const json=(data,status=200)=>Response.json(data,{status,headers:{"Cache-Control":"no-store"}});
const clean=(v,max=1000)=>String(v??"").trim().slice(0,max);
const num=(v)=>{
  if(v===null||v===undefined||String(v).trim()==="")return null;
  const n=Number(String(v).replace(/\s/g,"").replace(",","."));
  return Number.isFinite(n)?n:null;
};
async function schema(db){
  await db.prepare(`
    CREATE TABLE IF NOT EXISTS upsell_pairs(
      row_index INTEGER PRIMARY KEY,
      primary_sku TEXT NOT NULL,
      related_sku TEXT NOT NULL,
      offer_queue TEXT,
      cell_order INTEGER,
      primary_title TEXT,
      related_title TEXT,
      related_photo TEXT,
      related_url TEXT,
      related_cost REAL,
      related_stock TEXT,
      primary_photo TEXT,
      primary_url TEXT,
      primary_cost REAL,
      imported_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
  `).run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_upsell_primary_sku ON upsell_pairs(primary_sku)").run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_upsell_primary_title ON upsell_pairs(primary_title)").run();
  await db.prepare(`
    CREATE TABLE IF NOT EXISTS upsell_staging(
      upload_id TEXT NOT NULL,
      row_index INTEGER NOT NULL,
      primary_sku TEXT NOT NULL,
      related_sku TEXT NOT NULL,
      offer_queue TEXT,
      cell_order INTEGER,
      primary_title TEXT,
      related_title TEXT,
      related_photo TEXT,
      related_url TEXT,
      related_cost REAL,
      related_stock TEXT,
      primary_photo TEXT,
      primary_url TEXT,
      primary_cost REAL,
      created_at TEXT DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY(upload_id,row_index)
    )
  `).run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_upsell_staging_upload ON upsell_staging(upload_id)").run();
}
function normalize(row,index){
  const primarySku=clean(row.primary_sku,120),relatedSku=clean(row.related_sku,120);
  if(!primarySku||!relatedSku)throw Error("У рядку "+(index+2)+" немає артикула основного або супутнього товару.");
  return {
    row_index:index+1,primary_sku:primarySku,related_sku:relatedSku,
    offer_queue:clean(row.offer_queue,100),cell_order:Number.isFinite(Number(row.cell_order))?Number(row.cell_order):null,
    primary_title:clean(row.primary_title,1000),related_title:clean(row.related_title,1000),
    related_photo:clean(row.related_photo,2000),related_url:clean(row.related_url,2000),
    related_cost:num(row.related_cost),related_stock:clean(row.related_stock,100),
    primary_photo:clean(row.primary_photo,2000),primary_url:clean(row.primary_url,2000),
    primary_cost:num(row.primary_cost)
  };
}
export async function onRequest({request,env,data}){
  if(!["manager","boss"].includes(data.role))return json({status:"error",message:"Потрібен вхід."},401);
  const db=env.TASKS_DB;
  if(!db)return json({status:"error",message:"База даних сайту не підключена (TASKS_DB)."},503);
  const url=new URL(request.url),action=url.pathname.split("/").slice(2).join("/");
  try{
    await schema(db);
    await db.prepare("DELETE FROM upsell_staging WHERE created_at < datetime('now','-1 day')").run();
    if(request.method==="GET"&&action==="stats"){
      const stats=await db.prepare("SELECT COUNT(*) AS pairs, COUNT(DISTINCT primary_sku) AS products FROM upsell_pairs").first();
      return json({pairs:Number(stats?.pairs||0),products:Number(stats?.products||0)});
    }
    if(request.method==="GET"&&action==="search"){
      const q=clean(url.searchParams.get("q"),120);
      if(!q)return json({items:[],total:0});
      const like="%"+q+"%";
      const result=await db.prepare("SELECT p.primary_sku AS sku, p.primary_title AS title, p.primary_photo AS photo, p.primary_url AS url, p.primary_cost AS cost, (SELECT COUNT(*) FROM upsell_pairs x WHERE x.primary_sku=p.primary_sku) AS related_count FROM upsell_pairs p JOIN (SELECT primary_sku, MIN(row_index) AS first_row FROM upsell_pairs WHERE primary_sku LIKE ? OR primary_title LIKE ? GROUP BY primary_sku) q ON q.primary_sku=p.primary_sku AND q.first_row=p.row_index ORDER BY p.primary_title LIMIT 50").bind(like,like).all();
      return json({items:result.results||[],total:(result.results||[]).length});
    }
    if(request.method==="GET"&&action==="item"){
      const sku=clean(url.searchParams.get("sku"),120);
      if(!sku)return json({status:"error",message:"Не вказано артикул."},400);
      const primary=await db.prepare("SELECT primary_sku AS sku, MAX(primary_title) AS title, MAX(primary_photo) AS photo, MAX(primary_url) AS url, MAX(primary_cost) AS cost, COUNT(*) AS related_count FROM upsell_pairs WHERE primary_sku=? GROUP BY primary_sku").bind(sku).first();
      if(!primary)return json({status:"error",message:"Основний товар не знайдено."},404);
      const related=await db.prepare("SELECT related_sku AS sku, related_title AS title, related_photo AS photo, related_url AS url, related_cost AS cost, related_stock AS stock, offer_queue, cell_order FROM upsell_pairs WHERE primary_sku=? ORDER BY CASE WHEN offer_queue GLOB '[0-9]*' THEN CAST(offer_queue AS INTEGER) ELSE 999999 END, cell_order, row_index").bind(sku).all();
      return json({primary,related:related.results||[]});
    }
    if(request.method==="POST"&&action==="import/chunk"){
      if(data.role!=="boss")return json({status:"forbidden",message:"Імпорт доступний лише керівнику."},403);
      const body=await request.json(),uploadId=clean(body.upload_id,80),rows=body.rows;
      if(!/^[a-zA-Z0-9_-]{12,80}$/.test(uploadId)||!Array.isArray(rows)||rows.length<1||rows.length>100)return json({status:"error",message:"Некоректний пакет імпорту."},400);
      const normalized=rows.map((r,i)=>normalize(r,Number(body.start_index||0)+i));
      const statements=normalized.map(r=>db.prepare("INSERT OR REPLACE INTO upsell_staging(upload_id,row_index,primary_sku,related_sku,offer_queue,cell_order,primary_title,related_title,related_photo,related_url,related_cost,related_stock,primary_photo,primary_url,primary_cost) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)").bind(uploadId,r.row_index,r.primary_sku,r.related_sku,r.offer_queue,r.cell_order,r.primary_title,r.related_title,r.related_photo,r.related_url,r.related_cost,r.related_stock,r.primary_photo,r.primary_url,r.primary_cost));
      await db.batch(statements);
      const count=await db.prepare("SELECT COUNT(*) AS n FROM upsell_staging WHERE upload_id=?").bind(uploadId).first();
      return json({status:"ok",received:count?.n||0});
    }
    if(request.method==="POST"&&action==="import/commit"){
      if(data.role!=="boss")return json({status:"forbidden",message:"Імпорт доступний лише керівнику."},403);
      const body=await request.json(),uploadId=clean(body.upload_id,80),expected=Number(body.expected_rows);
      if(!/^[a-zA-Z0-9_-]{12,80}$/.test(uploadId)||!Number.isInteger(expected)||expected<1)return json({status:"error",message:"Некоректні параметри підтвердження."},400);
      const count=await db.prepare("SELECT COUNT(*) AS n FROM upsell_staging WHERE upload_id=?").bind(uploadId).first();
      if(Number(count?.n||0)!==expected)return json({status:"error",message:"Отримано "+Number(count?.n||0)+" із "+expected+" рядків. Попередні дані не змінено."},409);
      const result=await db.batch([
        db.prepare("DELETE FROM upsell_pairs"),
        db.prepare("INSERT INTO upsell_pairs(row_index,primary_sku,related_sku,offer_queue,cell_order,primary_title,related_title,related_photo,related_url,related_cost,related_stock,primary_photo,primary_url,primary_cost) SELECT row_index,primary_sku,related_sku,offer_queue,cell_order,primary_title,related_title,related_photo,related_url,related_cost,related_stock,primary_photo,primary_url,primary_cost FROM upsell_staging WHERE upload_id=?").bind(uploadId),
        db.prepare("DELETE FROM upsell_staging WHERE upload_id=?").bind(uploadId)
      ]);
      const stats=await db.prepare("SELECT COUNT(*) AS pairs, COUNT(DISTINCT primary_sku) AS products FROM upsell_pairs").first();
      return json({status:"ok",message:"Каталог повністю оновлено.",pairs:stats?.pairs||0,products:stats?.products||0});
    }
    return json({status:"error",message:"Маршрут не знайдено."},404);
  }catch(error){
    return json({status:"error",message:String(error?.message||error)},400);
  }
}
