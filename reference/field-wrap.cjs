const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const grayscale=process.argv.includes('--diagnose-grayscale');
const messages=process.argv.includes('--messages');
const dir=path.resolve(__dirname,messages?'../.local/field-messages':'../.local/field-wrap',grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'field-wrap.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 try{
  const tests=[],p=await browser.newPage({viewport:{width:960,height:540}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const horizontal of [false,true])for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
   const id=tests.length;
   await p.evaluate(o=>show(o),{scheme,rtl,horizontal,messages});
   await p.waitForSelector('label');
   await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   const boxes=await p.locator('.fui-Field').evaluateAll(els=>els.map(el=>{
    const box=e=>{const {x,y,width,height}=e.getBoundingClientRect();return [x,y,width,height]};
    const field=[el,...el.querySelectorAll('label,.control,.fui-Field__hint,.fui-Label__required,.fui-Field__validationMessage,.fui-Field__validationMessageIcon')].map(e=>[e.classList[0],...box(e)]);
    const label=el.querySelector('label'),css=getComputedStyle(label);
    const content=field.find(b=>b[0]==='fui-Label').slice();
    content[2]+=parseFloat(css.paddingTop);
    content[4]-=parseFloat(css.paddingTop)+parseFloat(css.paddingBottom);
    field.push(['label-content',...content.slice(1)]);
    return field;
   }));
   assert.equal(boxes.length,9);
   await p.screenshot({path:path.join(dir,id+'.png')});
   tests.push({id,scheme,rtl,horizontal,boxes});
  }
  fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
