import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {columnPosts,getCategories,changeCategory,removeCategory} from '../editorial/catalog.mjs';
import {article,archive,validate} from '../editorial/render.mjs';
const d=JSON.parse(await readFile(new URL('../content/editorial.json',import.meta.url)));
const visible=new Set(columnPosts(d).map(p=>p.slug));
for(const p of d.posts){const related=article(d,p).split('class="story-grid related"')[1];for(const m of related.matchAll(/href="\/stories\/([^/]+)\//g))assert.ok(visible.has(m[1]));}
for(const c of getCategories(d))assert.equal(archive(d).includes(`data-filter="${c}"`),columnPosts(d).some(p=>p.category===c));
const old=d.posts[0].category;
changeCategory(d,old,'수정한 분류');assert.equal(d.posts[0].category,'수정한 분류');assert.deepEqual(validate(d),[]);
changeCategory(d,null,'추가 분류');assert.throws(()=>changeCategory(d,null,'추가 분류'));
assert.throws(()=>removeCategory(d,'수정한 분류','없는 분류'));
removeCategory(d,'수정한 분류','추가 분류');assert.equal(d.posts[0].category,'추가 분류');assert.ok(!getCategories(d).includes('수정한 분류'));assert.deepEqual(validate(d),[]);
console.log('PASS: related/list consistency, empty filters, category rename and reassignment');

// Every new public column reaches the first photo section, independent of featured/order.
const {magazineHome}=await import('../editorial/magazine-home.mjs');
const current=JSON.parse(await readFile(new URL('../content/editorial.json',import.meta.url)));
const fresh=structuredClone(current.posts.find(p=>p.photoCredit));
fresh.slug='future-unfeatured-column';fresh.title='새 공개 칼럼';fresh.date=new Date(Math.max(...current.posts.map(p=>Date.parse(p.date)))+86400000).toISOString().slice(0,10);
fresh.published=true;fresh.featured=false;delete fresh.photoCredit;
current.posts.push(fresh);
const newestGrid=html=>html.split('class="grid latest-columns"')[1].split('</section>')[0];
let html=magazineHome(current),grid=newestGrid(html);
assert.equal([...grid.matchAll(/class="card"/g)].length,12);
assert.ok(grid.indexOf('/stories/'+fresh.slug+'/')<grid.indexOf('/stories/'+current.posts[0].slug+'/'));
assert.ok(grid.includes('src="'+fresh.image+'"'));
fresh.featured=true;assert.ok(newestGrid(magazineHome(current)).includes('/stories/'+fresh.slug+'/'));
fresh.published=false;assert.ok(!magazineHome(current).includes('/stories/'+fresh.slug+'/'));
const original=JSON.parse(await readFile(new URL('../content/editorial.json',import.meta.url)));
for(const p of [...columnPosts(original)].sort((a,b)=>b.date.localeCompare(a.date)).slice(0,12))assert.ok(newestGrid(magazineHome(original)).includes('/stories/'+p.slug+'/'));
console.log('PASS: latest-first photo cards; new public posts appear without featured, attribution or manual reordering; private posts excluded; all current latest columns linked');
