import { readFile, mkdir, writeFile } from "node:fs/promises";
import { buildFiles } from "../editorial/render.mjs";
const d=JSON.parse(await readFile(new URL("../content/editorial.json",import.meta.url),"utf8"));
for(const [path,content] of Object.entries(buildFiles(d))){
 if(content===null)continue;
 const url=new URL(`../${path}`,import.meta.url);
 await mkdir(new URL(".",url),{recursive:true});
 await writeFile(url,content);
}
await import("./build-classic-sermons.mjs");
await import("./build-jobs.mjs");
console.log("Editorial pages built. Existing walk and journey untouched.");
