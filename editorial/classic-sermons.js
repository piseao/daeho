const search=document.querySelector('#classic-search');
if(search){
 const query=document.querySelector('#classic-query'),status=document.querySelector('#classic-status');
 const cards=[...document.querySelectorAll('[data-sermon]')];
 const filter=()=>{const terms=query.value.trim().toLowerCase().split(/\s+/).filter(Boolean);let count=0;for(const card of cards){const visible=(status.value==='all'||card.dataset.status===status.value)&&terms.every(t=>card.dataset.search.includes(t));card.hidden=!visible;if(visible)count++;}document.querySelector('#classic-count').textContent=`${count}편의 설교`;document.querySelector('#classic-empty').hidden=count>0;};
 search.addEventListener('submit',event=>{event.preventDefault();filter();});query.addEventListener('input',filter);status.addEventListener('change',filter);
}
const tools=document.querySelector('.classic-tools');
if(tools){
 tools.hidden=false;
 let size=19;
 try{const saved=Number(localStorage.getItem('sdnf-classic-font'));if(saved>=16&&saved<=26)size=saved;}catch{}
 const apply=()=>{document.querySelector('.classics').style.setProperty('--classic-font',`${size}px`);document.querySelector('#classic-font-status').textContent=`${size}px`;for(const button of tools.querySelectorAll('[data-font]'))button.disabled=Number(button.dataset.font)<0?size<=16:size>=26;};
 apply();
 for(const button of tools.querySelectorAll('[data-font]'))button.addEventListener('click',()=>{size=Math.max(16,Math.min(26,size+Number(button.dataset.font)));apply();try{localStorage.setItem('sdnf-classic-font',String(size));}catch{}});
 const toggle=document.querySelector('#classic-source-toggle');
 if(toggle)toggle.addEventListener('click',()=>{const open=toggle.getAttribute('aria-pressed')!=='true';for(const source of document.querySelectorAll('.classic-source'))source.open=open;toggle.setAttribute('aria-pressed',String(open));toggle.textContent=open?'영어 원문 모두 접기':'영어 원문 모두 펼치기';});
}
