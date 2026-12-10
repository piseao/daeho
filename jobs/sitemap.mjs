const origin='https://sodonotfear.com';
const entries=xml=>[...String(xml).matchAll(/<url>\s*<loc>(https:\/\/sodonotfear\.com\/jobs\/[^<]*)<\/loc>[\s\S]*?<\/url>/g)].map(m=>m[0]);
export function mergeStoredJobsSitemap(xml,jobsXML){
 const base=String(xml).replace(/<url>\s*<loc>https:\/\/sodonotfear\.com\/jobs\/[\s\S]*?<\/url>/g,'');
 return base.replace('</urlset>',entries(jobsXML).join('')+'</urlset>');
}
export function appendJobsSitemap(xml,files){
 const urls=Object.entries(files).filter(([path,html])=>path.startsWith('jobs/')&&path.endsWith('.html')&&!html.includes('content="noindex,follow"')).map(([path])=>`<url><loc>${origin}/${path.replace(/index\.html$/,'')}</loc></url>`).join('');
 return mergeStoredJobsSitemap(xml,'<urlset>'+urls+'</urlset>');
}
