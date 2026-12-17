const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/radio-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'radio-provider.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:424,height:128}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const input=p.locator('input');
 const tests=[],traces=[];
 for(let scheme=0;scheme<9;scheme++)for(const reverse of [false,true])for(const disabled of [false,true]){
  const id=tests.length,cfg={scheme,reverse,disabled,value:disabled?'night':'day'};
  await p.evaluate(cfg=>show(cfg),cfg);await input.first().waitFor();await p.waitForTimeout(120);
  const boxes=await p.locator('.fui-Radio').evaluateAll(nodes=>nodes.flatMap(n=>[n,n.querySelector('.fui-Radio__indicator'),n.querySelector('label')].map(x=>{const b=x.getBoundingClientRect();return [x.classList[0],b.x,b.y,b.width,b.height]})));
  assert.equal(boxes.length,12);
  tests.push({...cfg,id,boxes});await p.screenshot({path:path.join(dir,id+'.png')});
 }
 for(const reverse of [false,true])for(const controlled of [false,true]){
  await p.evaluate(c=>show(c),{scheme:0,reverse,controlled,value:'day'});await p.waitForTimeout(160);
  const steps=[];
  for(const key of ['Tab','ArrowRight','ArrowLeft','ArrowDown','ArrowDown','ArrowDown','ArrowUp','Space']){
   await p.keyboard.press(key);
   const state=await p.evaluate(()=>({active:[...document.querySelectorAll('input')].indexOf(document.activeElement),value:document.querySelector(':checked')?.value,events:changes.map(v=>'/'+v).join('')}));
   steps.push({key,...state});
  }
  traces.push({reverse,controlled,steps});
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 fs.writeFileSync(path.join(dir,'keys.json'),JSON.stringify(traces));
 }finally{await browser.close()}
})();
