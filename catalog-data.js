/* Public editorial catalog; only published rows are visible under RLS. */
const TTcatalogLabels={skincare:"Уходовая косметика",makeup:"Декоративная косметика",clothing:"Одежда",fashion:"Мода и стиль",lifestyle:"Lifestyle"};
const TTcatalogLabel=a=>(a||[]).map(x=>TTcatalogLabels[x]||x).join(" / ");
const TTcatalogReady=(async()=>{
 if(!window.TT?.db)throw Error("База недоступна");
 async function all(table,columns){let rows=[];for(let start=0;;start+=200){const r=await TT.db.from(table).select(columns).order("id").range(start,start+199);if(r.error)throw r.error;rows.push(...r.data);if(r.data.length<200)return rows}}
 const [creators,integrations]=await Promise.all([all("catalog_creators","id,name,platform,profile_url,country,city,categories,followers,followers_checked_at,bio,claimed_user_id"),all("catalog_integrations","id,title,categories,formats,published_on,summary,editorial_analysis,metrics,source_url,featured_month,creator_id,brand_id,catalog_creators(name),catalog_brands(name)")]);
 for(const p of creators){PEOPLE.push({id:p.id,name:p.name,country:(p.country||"").toUpperCase(),city:p.city,tag:TTcatalogLabel(p.categories),categories:p.categories,bio:p.bio||"",url:p.profile_url,platform:p.platform,followers:p.followers,followers_checked_at:p.followers_checked_at,claimed_user_id:p.claimed_user_id,color:"cream",initials:p.name.slice(0,2).toUpperCase(),catalog:true})}
 for(const c of integrations){CASES.push({id:c.id,title:c.title,label:TTcatalogLabel(c.categories),categories:c.categories,formats:c.formats,date:c.published_on?new Date(c.published_on+"T12:00:00").toLocaleDateString("ru-RU"):"Дата не указана",sortDate:c.published_on||"",intro:c.summary||"",body:[c.summary,c.editorial_analysis].filter(Boolean).join("\n\n"),metrics:c.metrics,source:c.source_url,creatorId:c.creator_id,brandName:c.catalog_brands?.name,creatorName:c.catalog_creators?.name,featuredMonth:c.featured_month,color:"pink",initials:(c.catalog_brands?.name||c.title).slice(0,12),catalog:true})}
 return true;
})().catch(e=>{console.error("Catalog:",e);return false});
