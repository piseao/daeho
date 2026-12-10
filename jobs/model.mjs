export const REGION_NAMES=['서울','부산','대구','인천','광주','대전','울산','세종','경기','강원','충북','충남','전북','전남','경북','경남','제주','해외','미확인'];
export const ROLE_NAMES=['담임목사','부목사','목사','전도사','교육전도사','기타','미확인'];
export const WORK_NAMES=['전임','준전임','파트타임','미기재'];
export const FIELD_NAMES=['청년','청소년','어린이','찬양','행정','기타'];
export const STATUS_NAMES={open:'모집 중',closed:'모집 종료',expired:'마감일 경과',review:'확인 필요',hidden:'숨김'};
export const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function safeURL(value){try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password?u.href:'';}catch{return '';}}
export const validID=s=>typeof s==='string'&&/^[a-z0-9][a-z0-9-]{0,99}$/.test(s);
export const kstDate=(now=new Date())=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(now);
export function validateSources(d){
 if(d?.version!==1||!Array.isArray(d.sources)||d.sources.length>60)throw Error('출처 데이터 형식을 확인하세요.');
 const ids=new Set();for(const s of d.sources){if(!validID(s.id)||ids.has(s.id))throw Error('출처 ID 중복/오류');ids.add(s.id);if(!s.name||!safeURL(s.home)||!safeURL(s.board)||new URL(s.home).hostname!==new URL(s.board).hostname)throw Error('출처 이름과 공식·게시판 주소를 확인하세요.');if(typeof s.enabled!=='boolean'||!['pending','index-only','blocked'].includes(s.policy?.mode))throw Error('수집 정책을 확인하세요.');if(s.enabled&&s.policy.mode!=='index-only')throw Error('이용 조건 검토가 끝난 색인용 출처만 활성화할 수 있습니다.');if(!['rss'].includes(s.adapter)&&s.enabled)throw Error('구현·검증한 수집기만 활성화할 수 있습니다.');if(s.enabled&&(!safeURL(s.feed)||new URL(s.feed).hostname!==new URL(s.home).hostname))throw Error('활성 출처에는 같은 공식 도메인의 RSS 주소가 필요합니다.');if(s.enabled&&(!s.policy.evidence||!safeURL(s.policy.url)||!s.policy.checkedAt))throw Error('활성 출처의 정책 근거·주소·확인일이 필요합니다.');}
 return d;
}
const allowed=['title','church','churchURL','family','denomination','region','district','roles','workTypes','fields','qualifications','compensation','schedule','housing','applicationMethod','deadline','status','summary','verifiedByChurch','mergeInto','splitFrom','note'];
const limits={title:240,church:160,churchURL:1000,family:50,denomination:160,region:30,district:80,qualifications:1000,compensation:300,schedule:300,housing:200,applicationMethod:300,summary:1000,note:500,deadline:10,status:20,mergeInto:100,splitFrom:100};
export function validateOverrides(d,collection){
 if(d?.version!==1||!d.records||Array.isArray(d.records)||!Array.isArray(d.audit)||d.audit.length>1000)throw Error('관리자 수정 형식 오류');
 const ids=new Set(collection.records.map(r=>r.id));
 for(const [id,o] of Object.entries(d.records)){
  if(!validID(id)||!ids.has(id)||!o||Array.isArray(o))throw Error('존재하는 공고만 수정할 수 있습니다.');
  for(const [k,v] of Object.entries(o)){if(!allowed.includes(k))throw Error('지원하지 않는 수정 항목: '+k);if(k==='verifiedByChurch'){if(v!==false&&v!==true)throw Error('확인 상태 오류');if(v&&!o.note?.trim())throw Error('교회 직접 확인은 공식 연락 경로로 확인한 근거를 메모하세요. 개인정보는 적지 마세요.');}else if(['roles','workTypes','fields'].includes(k)){const list=k==='roles'?ROLE_NAMES:k==='workTypes'?WORK_NAMES:FIELD_NAMES;if(!Array.isArray(v)||v.length>10||v.some(a=>!list.includes(a)))throw Error('분류 값 오류');}else if(typeof v!=='string'||v.length>(limits[k]||1000))throw Error('수정 내용 길이/형식 오류');}
  if(o.region&&!REGION_NAMES.includes(o.region))throw Error('지역 값 오류');
  if(o.churchURL&&!safeURL(o.churchURL))throw Error('교회 홈페이지는 https 주소를 사용하세요.');
  if(o.status&&!Object.hasOwn(STATUS_NAMES,o.status))throw Error('상태 값 오류');
  if(o.deadline&&!/^\d{4}-\d{2}-\d{2}$/.test(o.deadline))throw Error('마감일 오류');
  for(const k of ['mergeInto','splitFrom'])if(o[k]&&(!ids.has(o[k])||o[k]===id))throw Error('다른 실제 공고 ID를 선택하세요.');
 }
 for(const id of ids){const seen=new Set();let cur=id;const edge=k=>Object.hasOwn(d.records[k]||{},'mergeInto')?d.records[k].mergeInto:(d.records[k]?.splitFrom?'':collection.records.find(r=>r.id===k)?.autoMergeInto);while(edge(cur)){if(seen.has(cur))throw Error('병합 순환은 허용하지 않습니다.');seen.add(cur);cur=edge(cur);}}
 return d;
}
export function validateCollection(d,sources){
 if(d?.version!==1||!Array.isArray(d.records)||d.records.length>10000||!d.sourceStates)throw Error('수집 데이터 형식 오류');
 const seen=new Set(),src=new Map(sources.sources.map(s=>[s.id,s]));
 for(const r of d.records){if(!validID(r.id)||seen.has(r.id)||!src.has(r.sourceId)||!r.sourceID||!safeURL(r.sourceURL)||new URL(r.sourceURL).hostname!==new URL(src.get(r.sourceId).board).hostname)throw Error('수집 공고 식별자·원문 주소 오류');seen.add(r.id);if(!r.title||r.title.length>240||!r.firstCollectedAt||!r.lastCheckedAt)throw Error('공고 제목·확인일 오류');if(!Array.isArray(r.roles)||!Array.isArray(r.workTypes)||!Array.isArray(r.fields)||!r.evidence||!Array.isArray(r.history)||r.history.length>40)throw Error('공고 분류·근거·이력 오류');}
 return d;
}
export function effectiveJobs(sources,collected,overrides,now=new Date()){
 validateSources(sources);validateCollection(collected,sources);validateOverrides(overrides,collected);
 const src=new Map(sources.sources.map(s=>[s.id,s])),today=kstDate(now),byID=new Map();
 for(const raw of collected.records){const o=overrides.records[raw.id]||{},r={...raw,...o};r.source=src.get(raw.sourceId);r.verifiedByChurch=!!o.verifiedByChurch;r.sources=[{id:raw.sourceId,name:r.source.name,url:raw.sourceURL,sourceID:raw.sourceID,lastCheckedAt:raw.lastCheckedAt}];r.status=o.status||((raw.reviewRequired||!raw.deadline)&&raw.status==='open'?'review':raw.status)||'review';if(r.status==='open'&&r.deadline&&r.deadline<today)r.status='expired';r.stale=now.getTime()-Date.parse(raw.lastCheckedAt)>3*86400000||!!collected.sourceStates[r.sourceId]?.error;r.reviewReasons=[...(raw.reviewReasons||[])];if(r.stale)r.reviewReasons.push('원문 확인 지연');if(!r.deadline)r.reviewReasons.push('마감일 미기재·재확인 필요');r.roles=r.roles.length?r.roles:['미확인'];r.workTypes=r.workTypes.length?r.workTypes:['미기재'];byID.set(r.id,r);}
 for(const r of byID.values()){const edit=overrides.records[r.id]||{};const into=Object.hasOwn(edit,'mergeInto')?edit.mergeInto:(edit.splitFrom?'':r.autoMergeInto);if(into){let target=byID.get(into);const next=k=>Object.hasOwn(overrides.records[k]||{},'mergeInto')?overrides.records[k].mergeInto:(overrides.records[k]?.splitFrom?'':byID.get(k)?.autoMergeInto);while(next(target.id))target=byID.get(next(target.id));target.sources.push(...r.sources);r.mergedInto=target.id;}}
 return [...byID.values()];
}
export const visibleJobs=jobs=>jobs.filter(j=>j.status!=='hidden'&&!j.mergedInto);
export function matches(j,f){const includes=(v,k)=>!v||j[k]===v;return includes(f.region,'region')&&includes(f.district,'district')&&includes(f.family,'family')&&includes(f.denomination,'denomination')&&(!f.role||j.roles.includes(f.role))&&(!f.work||j.workTypes.includes(f.work))&&(!f.field||j.fields.includes(f.field))&&(!f.status||j.status===f.status)&&(!f.q||[j.title,j.church,j.region,j.district,j.denomination,...j.roles,...j.fields].join(' ').toLowerCase().includes(f.q.toLowerCase()));}
export function sortJobs(jobs,sort='latest'){const rank=j=>j.status==='open'?0:j.status==='review'?1:2;return [...jobs].sort((a,b)=>rank(a)-rank(b)||(sort==='deadline'?(a.deadline||'9999').localeCompare(b.deadline||'9999'):0)||(b.postedAt||b.firstCollectedAt).localeCompare(a.postedAt||a.firstCollectedAt)||a.id.localeCompare(b.id));}
