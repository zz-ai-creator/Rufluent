const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-menu');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-menu.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let id=0;id<4;id++){
 const c={id,rtl:!!(id&1),small:!!(id&2),dark:id===1||id===2,steps:[]};
 const p=await browser.newPage({viewport:{width:320,height:360}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 await p.waitForTimeout(350);
 const sequence='Tab ArrowDown ArrowDown Enter ArrowDown Escape Space End Enter ArrowUp ArrowDown Enter ArrowUp Space ArrowDown click:More click:Duplicate click:More click:outside ArrowDown ArrowDown ArrowUp Home End ArrowUp Enter Tab ArrowUp Enter Shift+Tab';
 for(const key of sequence.split(' ')){
  let pointer;
  if(key.startsWith('click:')){
   if(key==='click:outside')pointer=[150,320];
   else{
    const b=await p.getByRole(key==='click:More'?'button':'menuitem',{name:key.slice(6),exact:true}).boundingBox({timeout:2000});
    pointer=[b.x+b.width/2,b.y+b.height/2];
   }
   await p.mouse.click(...pointer);
  }else await p.keyboard.press(key);
  await p.waitForTimeout(220);
  const state=await p.evaluate(()=>({focus:document.activeElement===document.body?'':document.activeElement.getAttribute('aria-label')||document.activeElement.innerText,events:events.join(''),expanded:!!document.querySelector('[role=menu]')}));
  c.steps.push({key,pointer,...state});
 }
 if(!id)console.log(c.steps.slice(-4));
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
