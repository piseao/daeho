import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { shell } from '../editorial/render.mjs';
import { classicArticle } from '../editorial/classic-sermons.mjs';
import { classicSermons } from '../editorial/classic-sermon-catalog.mjs';
import { finalizePage } from '../editorial/finalize.mjs';
const root=new URL('../',import.meta.url);
const data=JSON.parse(await readFile(new URL('content/editorial.json',root),'utf8'));
for(const sermon of classicSermons.filter(s=>s.status==='ai-translated')){
 const directory=new URL('content/classic-sermons/whitefield/',root);
 const {translation}=await import(new URL(`${sermon.slug}.ko.mjs`,directory));
 const original=JSON.parse(await readFile(new URL(`originals/${sermon.slug}.json`,directory),'utf8'));
 if(original.id!==sermon.sourceId||original.title!==sermon.originalTitle)throw new Error('Original source identity mismatch');
 const path=`classic-sermons/whitefield/${sermon.slug}/index.html`;
 const target=new URL(path,root);await mkdir(new URL('.',target),{recursive:true});
 await writeFile(target,finalizePage(classicArticle(data,translation,original,shell),path,data));
 console.log('Built Korean full text:',path);
}
