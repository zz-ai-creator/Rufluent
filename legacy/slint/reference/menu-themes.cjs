const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/menu-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-themes.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:300,height:252}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 let id=0;
 for(const scheme of [0,1,2,3,4,5,6,7,8])for(const rtl of [false,true])for(const marked of [false,true]){
  const cfg={scheme,rtl,marked,'initial-roomy':marked};
  await p.evaluate(o=>{window.events='';document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},{id,...cfg});
  await p.waitForTimeout(240);
  cfg.boxes=await p.evaluate(()=>[...document.querySelectorAll('[role^=menuitem]')].map(e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]}));
  fs.writeFileSync(path.join(dir,id+'.boxes'),JSON.stringify(cfg.boxes));delete cfg.boxes;
  await p.screenshot({path:path.join(dir,id+'.png')});
  fs.writeFileSync(path.join(dir,id+'.json'),JSON.stringify(cfg));
  if(!marked&&[0,1,7].includes(scheme)){
   const steps=[];
   for(const key of 'Tab ArrowDown Space ArrowDown ArrowDown Enter ArrowDown Enter Home g ArrowDown Space r ArrowUp Space c c'.split(' ')){
    await p.keyboard.press(key);await p.waitForTimeout(55);
    steps.push(await p.evaluate(key=>({key,events:window.events,focus:document.activeElement.innerText.split('\n')[0],checked:[...document.querySelectorAll('[aria-checked=true]')].map(e=>e.innerText)}),key));
   }
   fs.writeFileSync(path.join(dir,id+'.keys'),JSON.stringify(steps));
  }
  id++;
 }
 }finally{await browser.close()}
})();
