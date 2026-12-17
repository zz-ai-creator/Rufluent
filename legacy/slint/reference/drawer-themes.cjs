const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-themes');
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const nav of [true,false]){
  const entry=nav?'nav-drawer.jsx':'drawer.jsx';
  const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,entry)],loader:{'.svg':'dataurl'},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
  const p=await browser.newPage({viewport:nav?{width:480,height:400}:{width:540,height:440},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(let layout=0;layout<(nav?4:6);layout++){
   const id=tests.length,position=['start','end','bottom'][layout%(nav?2:3)];
   const c={id,scheme,nav,rtl,position,end:position==='end',small:nav&&layout>1,overlay:!nav&&layout>=3};
   await p.evaluate(o=>{document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},c);
   await p.mouse.move(1,1);
   await p.waitForSelector(nav?'.fui-NavDrawer':'.fui-DrawerHeader');
   await p.evaluate(async()=>{await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));await Promise.allSettled(document.getAnimations().map(a=>a.finished))});
   c.boxes=await p.evaluate(nav=>Array.from(document.querySelectorAll(nav?'button,.fui-NavSectionHeader,.fui-NavDivider,.fui-AppItemStatic,.fui-NavDrawer':'button,.fui-DrawerHeaderTitle,[data-body],.fui-DrawerFooter,.fui-DrawerHeader,.fui-DrawerBody')).map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect();
    const name=el.tagName==='BUTTON'?el.ariaLabel||el.innerText:el.hasAttribute('data-body')?'description':el.classList[0];
    return [name,x,y,width,height];
   }),nav);
   assert(c.boxes.length>=8);
   await p.screenshot({path:path.join(dir,id+'.png'),animations:'disabled'});
   c.steps=[];
   for(const label of nav?['Saved','Help','Home','Close']:['Back',layout%3===0?'Save':layout%3===1?'Cancel':'Close']){
    const [,left,top,w,h]=c.boxes.find(b=>b[0]===label);
    const x=Math.floor(left+w/2),y=Math.floor(top+h/2);
    await p.mouse.click(x,y);await p.waitForTimeout(35);
    const log=await p.evaluate(()=>events.join(''));
    assert(log.endsWith(label),JSON.stringify({id,label,log}));
    c.steps.push({label,x,y,log});
   }
   tests.push(c);
  }
  await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2),'utf8');
 }finally{await browser.close()}
})();
