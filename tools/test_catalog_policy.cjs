const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const creators = [{id:'has-work',name:'Creator',categories:[]}, {id:'empty',name:'Empty',categories:[]}];
const cases = [
 {id:'current',creator_id:'has-work',title:'Current',categories:['beauty'],published_on:'2026-12-10',featured_month:'2026-12-01',editorial_featured:true},
 {id:'old',title:'Old',categories:['beauty'],published_on:'2025-12-10',featured_month:'2026-12-01',editorial_featured:true},
 {id:'unselected',title:'Not selected',categories:['beauty'],published_on:'2026-12-15',featured_month:'2026-12-01',editorial_featured:false}
];
const db = {from(table){return {select(){return this},order(){return this},range(){return Promise.resolve({data:table==='catalog_creators'?creators:cases,error:null})}}}};
const context = vm.createContext({TT:{db},window:{TT:{db}},CASES:[],PEOPLE:[],console});
vm.runInContext(fs.readFileSync(require('node:path').join(__dirname,'../catalog-data.js'),'utf8'),context);
(async()=>{assert.equal(await vm.runInContext('TTcatalogReady',context),true);assert.equal(context.PEOPLE.length,1);assert.equal(context.PEOPLE[0].id,'has-work');assert.equal(context.PEOPLE[0].work_count,1);assert.equal(vm.runInContext('TTfeaturedCases().map(c=>c.id).join(",")',context),'current');console.log('PASS empty profile exclusion and explicit month/selection rules')})().catch(e=>{console.error(e);process.exit(1)});
