const {chromium}=require('playwright-core'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/presence');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'presence.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const page=await browser.newPage({reducedMotion:'no-preference'});
 await page.setContent('<div id="root"></div>');
 await page.addScriptTag({content:code});
 const cases=[];
 for(const keys of ['ABCDE','CAE','ACX','ABCXY','YB','', 'XY','YX','ZYQX','YZX','YXZ','YQ','QZX','']){
  await page.evaluate(keys=>show(keys),[...keys]);
  const steps=[];
  for(const time of [0,25,50,100,150,175,200]){
   if(['ACX','YQ'].includes(keys)&&time>100)break;
   const expected=await page.evaluate(t=>sample(t),time);
   steps.push({time,expected});
  }
  console.log(keys,steps[0].expected.map(x=>x[0]).join(''),steps[3].expected.map(x=>x[1]).join(' '),steps.at(-1).expected.map(x=>x[0]).join(''));
  cases.push({keys:[...keys],steps});
 }
 assert.equal(cases.at(-1).steps.at(-1).expected.length,0);
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(cases,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
