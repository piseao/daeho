import {github} from '../publisher.mjs';
import {buildJobsFiles,appendJobsSitemap} from '../../jobs/render.mjs';
import {validateSources,validateCollection,validateOverrides} from '../../jobs/model.mjs';
export {github};
const decode=s=>new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g,'')),c=>c.charCodeAt(0)));
export async function loadJobs(api){const ref=await api('git/ref/heads/main'),base=ref.object.sha;const read=async path=>{const r=await api('contents/'+path+'?ref='+base);return JSON.parse(decode(r.content));};const [editorial,sources,collected,overrides]=await Promise.all(['content/editorial.json','content/job-sources.json','content/jobs-collected.json','content/jobs-overrides.json'].map(read));validateSources(sources);validateCollection(collected,sources);validateOverrides(overrides,collected);return {base,editorial,sources,collected,overrides};}
export async function publishJobs(api,state){
 const {base,editorial,sources,collected,overrides}=state;validateSources(sources);validateCollection(collected,sources);validateOverrides(overrides,collected);
 if(sources.sources.some(s=>new URL(s.home).hostname==='example.org'))throw Error('새 출처의 실제 공식 주소를 입력하세요.');const ref=await api('git/ref/heads/main');if(ref.object.sha!==base)throw Error('수집 또는 다른 수정이 먼저 반영됐습니다. 초안을 백업한 뒤 최신 내용을 불러오세요. 덮어쓰지 않았습니다.');
 const parent=await api('git/commits/'+base);const files=buildJobsFiles(editorial,sources,collected,overrides);
 files['content/job-sources.json']=JSON.stringify(sources,null,2)+'\n';files['content/jobs-overrides.json']=JSON.stringify(overrides,null,2)+'\n';
 const sitemap=await api('contents/sitemap.xml?ref='+base);files['sitemap.xml']=appendJobsSitemap(decode(sitemap.content),files);
 const tree=await api('git/trees',{method:'POST',body:{base_tree:parent.tree.sha,tree:Object.entries(files).map(([path,content])=>({path,mode:'100644',type:'blob',content}))}});
 const commit=await api('git/commits',{method:'POST',body:{message:'Manage ministry job sources and overrides',tree:tree.sha,parents:[base]}});
 await api('git/refs/heads/main',{method:'PATCH',body:{sha:commit.sha,force:false}});return commit.sha;
}
