const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-drawer');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-drawer.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let id=0;id<20;id++){
 const nested=false,tabbable=id%2===1,rtl=id>=14?id!==16&&id!==17:!!(id&2),small=id>=14?id>=16:!!(id&4);
 const slots=['amt','a','m','t','am','at','mt'][Math.floor(id/2)]||'amt';
 const c={id:tests.length,split:true,slots,nested,dark:rtl,rtl,small,end:small,tabbable,steps:[]};
 const p=await browser.newPage({viewport:{width:480,height:400}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 await p.waitForTimeout(350);
 const sequence=slots!=='amt'?('Tab Tab ArrowDown'+' ArrowDown Space'.repeat(slots.length)+' ArrowDown ArrowUp Tab Shift+Tab Home End'):'Tab Tab ArrowDown Enter ArrowRight ArrowDown Space ArrowDown Enter ArrowDown Space ArrowDown ArrowUp ArrowUp Tab Shift+Tab ArrowUp Home End ArrowUp Space ArrowUp ArrowUp ArrowUp Enter';
 for(const key of sequence.split(' ')){
  let pointer;
  if(key.startsWith('click:')){
   const b=await p.getByText(key.slice(6),{exact:true}).boundingBox();
   pointer=[b.x+b.width/2,b.y+b.height/2];
   await p.mouse.click(...pointer);
  }else await p.keyboard.press(key);await p.waitForTimeout(nested&&['Enter','Space'].includes(key)?350:70);
  const state=await p.evaluate(()=>({pinned:document.querySelector('[aria-label=Pin]')?.getAttribute('aria-pressed')==='true',focus:document.activeElement.getAttribute('aria-label')||document.activeElement.innerText,events:events.join(''),selected:document.querySelector('[aria-current=page]')?.innerText||''}));
  c.steps.push({key,pointer,...state});
 }
 if(!id)console.log(c.steps.map(s=>s.key+'='+s.focus).join(' '));
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'split.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();