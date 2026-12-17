const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/nav-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-provider.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:300,height:300}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const tests=[];
 for(let id=0;id<8;id++){
  const cfg={id,scheme:[0,1,7][id%3],rtl:!!(id%2),multiple:id%4<2,drawer:id>=4,small:!!(id%2),steps:[]};
  await p.evaluate(o=>{document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},cfg);
  await p.waitForTimeout(150);
  const sequence=cfg.drawer?'Tab ArrowUp Home ArrowDown ArrowRight Enter ArrowDown Space ArrowDown Space ArrowDown Enter ArrowDown ArrowDown End ArrowUp ArrowLeft Home End ArrowUp ArrowUp ArrowUp ArrowDown':'Tab ArrowDown Tab Enter Tab Space Tab Enter Tab Space Shift+Tab Space Shift+Tab Shift+Tab Enter Tab';
  for(const key of sequence.split(' ')){
   await p.keyboard.press(key);await p.waitForTimeout(key==="Enter"||key==="Space"?350:65);
   const state=await p.evaluate(()=>({
    focus:document.activeElement.textContent,group:window.group,events:events.join(''),
    opened:[...document.querySelectorAll('.fui-NavCategoryItem[aria-expanded=true]')].map(e=>e.textContent).join(''),
    selected:document.querySelector('[aria-current=page]')?.textContent||''
   }));
   cfg.steps.push({key,...state});
  }
  if(id===0||id===4)console.log(cfg.steps.map(s=>s.key+'='+s.focus+'-'+s.opened).join(' '));
  tests.push(cfg);
 }
 fs.writeFileSync(path.join(dir,'keys.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
