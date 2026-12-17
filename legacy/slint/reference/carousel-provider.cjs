const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/carousel-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];

 for(const cardWidth of [null,120,[88,152,112,180,96,100,156]])for(const rtl of [false,true])for(const circular of [false,true]){
  const cfg={probe:true,exercise:true,rtl,circular,cardWidth};
  const p=await browser.newPage({viewport:{width:400,height:220},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForFunction(()=>window.carousel&&document.querySelectorAll('.fui-CarouselNavButton').length>1);
  const steps=[];
  for(const op of ['prev','next',1,1,...Array.from({length:cardWidth?7:4},(_,i)=>'card'+i),'next','prev',0]){
   const result=await p.evaluate(op=>{
    const ctx=window.carousel,e=new Event('click');
    if(typeof op==='number')return ctx.selectPageByIndex(e,op,true);
    if(op.startsWith('card'))return ctx.selectPageByElement(e,document.querySelectorAll('.fui-CarouselCard')[+op.slice(4)],true);
    return ctx.selectPageByDirection(e,op);
   },op);
   await p.waitForFunction(()=>window.events.at(-1)?.endsWith(String(window.carousel.activeIndex)),null,{timeout:2500});
   const state=await p.evaluate(()=>({active:window.carousel.activeIndex,count:document.querySelectorAll('.fui-CarouselNavButton').length,events:window.events.join('-')}));
   steps.push({op,result,...state});
  }
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})();
