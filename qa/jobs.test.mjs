import assert from 'node:assert/strict';
import {readFile,access} from 'node:fs/promises';
import {effectiveJobs,visibleJobs,matches,sortJobs,validateSources,validateOverrides} from '../jobs/model.mjs';
import {buildJobsFiles} from '../jobs/render.mjs';
import {mergeStoredJobsSitemap} from '../jobs/sitemap.mjs';
import {publishJobs} from '../admin/jobs/publisher.mjs';
const read=async name=>JSON.parse(await readFile(new URL('../content/'+name,import.meta.url),'utf8'));
const [editorial,sources,collected,overrides]=await Promise.all(['editorial.json','job-sources.json','jobs-collected.json','jobs-overrides.json'].map(read));
const state={editorial,sources,collected,overrides},jobs=effectiveJobs(sources,collected,overrides),visible=visibleJobs(jobs);
assert.ok(visible.length>0);assert.equal(sources.sources.filter(s=>s.enabled).length,1);
for(const j of visible){assert.ok(matches(j,{}));assert.ok(matches(j,{q:j.church}));assert.ok(!matches(j,{region:'not-a-region'}));if(!j.deadline&&!overrides.records[j.id]?.status)assert.equal(j.status,'review');}
const edited=structuredClone(overrides),id=collected.records[0].id;edited.records[id]={title:'<script>alert(1)</script>',summary:'<img src=x onerror=bad()>',status:'hidden'};
assert.ok(!visibleJobs(effectiveJobs(sources,collected,edited)).some(j=>j.id===id));
edited.records[id].status='review';const injected=buildJobsFiles(editorial,sources,collected,edited)['jobs/'+id+'/index.html'];assert.ok(injected.includes('&lt;script&gt;'));assert.ok(!injected.includes('<script>alert(1)'));assert.ok(!injected.includes('<img src=x'));
edited.records[id]={mergeInto:id};assert.throws(()=>validateOverrides(edited,collected));
edited.records[id]={mergeInto:collected.records[1].id};edited.records[collected.records[1].id]={mergeInto:id};assert.throws(()=>validateOverrides(edited,collected),/순환/);
const enabled=structuredClone(sources);enabled.sources.find(s=>s.id==='pck').enabled=true;assert.throws(()=>validateSources(enabled));
const files=buildJobsFiles(editorial,sources,collected,overrides);const titles=new Set();
for(const [path,html] of Object.entries(files)){
 if(!path.endsWith('.html'))continue;
 const title=html.match(/<title>(.*?)<\/title>/)?.[1];assert.ok(title);assert.ok(!titles.has(title),path);titles.add(title);
 assert.equal((html.match(/<h1[ >]/g)||[]).length,1,path);
 assert.ok(html.includes(`rel="canonical" href="https://sodonotfear.com/${path.replace(/index.html$/,'')}"`),path);
 assert.ok(!html.includes('"@type":"JobPosting"'));
 for(const [,raw] of html.matchAll(/(?:href|src)="(\/[^"#]*)(?:#[^"]*)?"/g)){
  const u=new URL(raw,'https://sodonotfear.com');let target=u.pathname.slice(1);if(!target||target.endsWith('/'))target+='index.html';
  if(!(target in files))await access(new URL('../'+target,import.meta.url));
 }
}
const sourceXML=files['jobs/sitemap.xml'];let xml='<urlset><url><loc>https://sodonotfear.com/</loc></url><url><loc>https://sodonotfear.com/classic-sermons/</loc></url></urlset>';
xml=mergeStoredJobsSitemap(xml,sourceXML);assert.equal(mergeStoredJobsSitemap(xml,sourceXML),xml);assert.ok(xml.includes('/classic-sermons/'));
const base='a'.repeat(40);let tree;
const api=async(path,args={})=>{if(path==='git/ref/heads/main')return {object:{sha:base}};if(path==='git/commits/'+base)return {tree:{sha:'current-complete-site'}};if(path.startsWith('contents/sitemap.xml'))return {content:Buffer.from(xml).toString('base64')};if(path==='git/trees'){tree=args.body;return {sha:'next-tree'};}if(path==='git/commits')return {sha:'b'.repeat(40)};if(path==='git/refs/heads/main'){assert.equal(args.body.force,false);return {};}throw Error(path);};
await publishJobs(api,{...state,base});assert.equal(tree.base_tree,'current-complete-site');assert.ok(!tree.tree.some(e=>e.sha===null));assert.ok(!tree.tree.some(e=>e.path==='content/editorial.json'||e.path==='content/jobs-collected.json'));assert.ok(tree.tree.find(e=>e.path==='sitemap.xml').content.includes('/classic-sermons/'));
let writes=0;await assert.rejects(()=>publishJobs(async(path,args)=>{if(args?.method)writes++;return {object:{sha:'c'.repeat(40)}};},{...state,base}),/다른 수정/);assert.equal(writes,0);
assert.equal(sortJobs([{id:'a',status:'review',postedAt:'2026-12-10'},{id:'b',status:'open',postedAt:'2026-12-01'}])[0].id,'b');
console.log(`PASS: ${visible.length} public job listings; safe rendering, filters, status, merge validation, links, SEO, sitemap preservation and concurrent admin publication.`);
