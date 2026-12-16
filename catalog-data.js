/* Public editorial catalog; only published rows are visible under RLS. */
const TTcatalogLabels={beauty:"Beauty",food_drinks:"Food & Drinks",sport_wellness:"Sport & Wellness",home_design:"Home & Design",skincare:"Уходовая косметика",makeup:"Декоративная косметика",clothing:"Одежда",fashion:"Мода и стиль",lifestyle:"Lifestyle"};
const TTcatalogLabel=a=>(a||[]).map(x=>TTcatalogLabels[x]||x).join(" / ");
// The issue date is an editorial choice, never inferred from an import date.
const TTeditorialMonth="2026-12";
const TTfeaturedCases=()=>CASES.filter(c=>c.editorial_featured&&c.featuredMonth===TTeditorialMonth+"-01"&&c.sortDate.startsWith(TTeditorialMonth+"-")).sort((a,b)=>Number(b.categories.includes("beauty"))-Number(a.categories.includes("beauty"))||b.sortDate.localeCompare(a.sortDate));
const TTcatalogReady=(async()=>{
 if(!window.TT?.db)throw Error("База недоступна");
 async function all(table,columns){let rows=[];for(let start=0;;start+=200){const r=await TT.db.from(table).select(columns).order("id").range(start,start+199);if(r.error)throw r.error;rows.push(...r.data);if(r.data.length<200)return rows}}
 const [creators,integrations]=await Promise.all([all("catalog_creators","id,name,platform,profile_url,country,city,categories,followers,followers_checked_at,bio,claimed_user_id,avatar_url,source_url,verified_at"),all("catalog_integrations","id,title,categories,formats,published_on,summary,editorial_analysis,metrics,source_url,featured_month,creator_id,brand_id,catalog_creators(name),catalog_brands(name),image_urls,video_urls,additional_sources,editorial_featured,media_health")]);
 const workCounts=new Map();
 for(const c of integrations){if(c.creator_id)workCounts.set(c.creator_id,(workCounts.get(c.creator_id)||0)+1)}
 for(const p of creators){if(!workCounts.has(p.id))continue;PEOPLE.push({id:p.id,work_count:workCounts.get(p.id),source_url:p.source_url,verified_at:p.verified_at,avatar_url:p.avatar_url,name:p.name,country:(p.country||"").toUpperCase(),city:p.city,tag:TTcatalogLabel(p.categories),categories:p.categories,bio:p.bio||"",url:p.profile_url,platform:p.platform,followers:p.followers,followers_checked_at:p.followers_checked_at,claimed_user_id:p.claimed_user_id,color:"cream",initials:p.name.slice(0,2).toUpperCase(),catalog:true})}
 for(const c of integrations){CASES.push({id:c.id,media_health:c.media_health,image_urls:c.image_urls,video_urls:c.video_urls,additional_sources:c.additional_sources,editorial_featured:c.editorial_featured,title:c.title,label:TTcatalogLabel(c.categories),categories:c.categories,formats:c.formats,date:c.published_on?new Date(c.published_on+"T12:00:00").toLocaleDateString("ru-RU"):"Дата не указана",sortDate:c.published_on||"",intro:c.summary||"",body:[c.summary,c.editorial_analysis].filter(Boolean).join("\n\n"),metrics:c.metrics,source:c.source_url,creatorId:c.creator_id,brandName:c.catalog_brands?.name,creatorName:c.catalog_creators?.name,featuredMonth:c.featured_month,color:"pink",initials:(c.catalog_brands?.name||c.title).slice(0,12),catalog:true})}
 return true;
})().catch(e=>{console.error("Catalog:",e);return false});
