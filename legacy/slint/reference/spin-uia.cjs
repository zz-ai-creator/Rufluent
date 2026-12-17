const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');

const dir=path.resolve(__dirname,'../.local/spin-uia');
fs.mkdirSync(dir,{recursive:true});
const bundle=file=>require('esbuild').buildSync({entryPoints:[path.join(__dirname,file)],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage();
 await p.setContent('<div id="root"></div>');
 await p.addScriptTag({content:bundle('spin.jsx')});
 await p.evaluate(()=>show({scheme:0,rtl:false}));
 const refs=await p.getByRole('spinbutton').evaluateAll(inputs=>inputs.map(el=>({
  name:el.getAttribute('aria-label'),enabled:!el.disabled,readonly:el.readOnly,
  range:['now','min','max'].map(k=>Number(el.getAttribute('aria-value'+k))).concat(Number(el.step)),
  buttons:[...el.closest('.fui-SpinButton').querySelectorAll('button')].map(b=>[b.getAttribute('aria-label'),!b.disabled])
 })));
 assert.equal(refs.length,32);
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(refs));
 const v=await browser.newPage();
 await v.setContent('<div id="root"></div>');
 await v.addScriptTag({content:bundle('spin-value.jsx')});
 await v.evaluate(()=>show({unbounded:true,rtl:false,dark:false}));
 const state=()=>v.getByRole('spinbutton').evaluateAll(inputs=>inputs.map(el=>({
   name:el.getAttribute('aria-label'),text:el.getAttribute('aria-valuetext')??el.value,
   range:['now','min','max'].map(k=>el.hasAttribute('aria-value'+k)?Number(el.getAttribute('aria-value'+k)):null)
 })));
 const values=[await state()];
 for(const i of [1,3,4,4,7]){
  await v.locator('.fui-SpinButton').nth(i).locator('button').first().click();
  values.push(await state());
 }
 fs.writeFileSync(path.join(dir,'values.json'),JSON.stringify(values));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
