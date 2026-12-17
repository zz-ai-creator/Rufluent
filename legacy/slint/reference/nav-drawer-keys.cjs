const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-drawer');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-drawer.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const nested of [false,true])for(const tabbable of (nested?[false]:[false,true]))for(const rtl of [false,true])for(const small of [false,true]){
 const c={id:tests.length,nested,dark:rtl,rtl,small,end:small,tabbable,steps:[]};
 const p=await browser.newPage({viewport:{width:480,height:400}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 await p.waitForTimeout(350);
 const sequence=nested?'Tab Tab ArrowDown ArrowDown Enter Tab Shift+Tab ArrowDown ArrowDown Tab Shift+Tab ArrowUp ArrowUp Space Tab Shift+Tab ArrowDown':tabbable?'Tab Tab Tab Enter Tab Tab Space Shift+Tab Shift+Tab Shift+Tab Shift+Tab Tab ArrowUp Tab':'Tab Tab ArrowDown Enter Tab Space Shift+Tab ArrowUp Shift+Tab Tab End Tab Shift+Tab Home Tab';
 for(const key of [...sequence.split(' '),'click:Saved','ArrowDown','Tab','Shift+Tab']){
  let pointer;
  if(key.startsWith('click:')){
   const b=await p.getByText(key.slice(6),{exact:true}).boundingBox();
   pointer=[b.x+b.width/2,b.y+b.height/2];
   await p.mouse.click(...pointer);
  }else await p.keyboard.press(key);await p.waitForTimeout(nested&&['Enter','Space'].includes(key)?350:70);
  const state=await p.evaluate(()=>({focus:document.activeElement.getAttribute('aria-label')||document.activeElement.innerText,events:events.join(''),selected:document.querySelector('[aria-current=page]')?.innerText||''}));
  c.steps.push({key,pointer,...state});
 }
 if(!small&&!rtl)console.log(c.steps.map(s=>s.key+'='+s.focus).join(' '));
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'keys.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();