const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toolbar-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({reducedMotion:'reduce'});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(const vertical of [false,true])for(let scale=0;scale<3;scale++){
  const id=tests.length,cfg={id,scheme,rtl,vertical,scale,size:['small','medium','large'][scale]};
  await p.setViewportSize(vertical?{width:160,height:400}:{width:400,height:100});
  cfg.boxes=await p.evaluate(c=>{document.documentElement.dir=c.rtl?'rtl':'ltr';return show(c)},cfg);
  await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
  cfg.boxes=await p.evaluate(c=>show(c),cfg);
  assert.equal(cfg.boxes.length,8);
  await p.screenshot({path:path.join(dir,id+'.png'),animations:'disabled'});
  cfg.steps=[];
  const next=rtl?'ArrowLeft':'ArrowRight';
  for(const op of ['Tab','Enter',next,'Space','ArrowDown','Enter',next,'Enter',next,'Space','Enter','End','Enter',next,'Home','ArrowUp',2,1,'Enter',5,7,0]){
   if(typeof op==='number'){
    const [,x,y,w,h]=cfg.boxes[op];
    await p.mouse.click(x+w/2,y+h/2);
   }else await p.keyboard.press(op);
   cfg.steps.push(await p.evaluate(op=>({op,focus:document.activeElement.ariaLabel||'',log:events.join(''),
    checked:[...document.querySelectorAll('[aria-pressed=true],[aria-checked=true]')].map(el=>el.ariaLabel).join('')}),op));
  }
  await p.mouse.move(1,1);
  tests.push(cfg);
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2),'utf8');
 }finally{await browser.close()}
})();
