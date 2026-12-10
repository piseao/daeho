import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {buildJobsFiles} from '../jobs/render.mjs';
import {appendJobsSitemap} from '../jobs/sitemap.mjs';
const root=new URL('../',import.meta.url);
const read=async path=>JSON.parse(await readFile(new URL(path,root),'utf8'));
const [editorial,sources,collected,overrides]=await Promise.all(['content/editorial.json','content/job-sources.json','content/jobs-collected.json','content/jobs-overrides.json'].map(read));
const files=buildJobsFiles(editorial,sources,collected,overrides);
for(const [path,content] of Object.entries(files)){
 const target=new URL(path,root);await mkdir(new URL('.',target),{recursive:true});await writeFile(target,content);
}
const sitemapURL=new URL('sitemap.xml',root);
await writeFile(sitemapURL,appendJobsSitemap(await readFile(sitemapURL,'utf8'),files));
console.log(`Built ministry board: ${collected.records.length} collected records, sources, report form and sitemap.`);
