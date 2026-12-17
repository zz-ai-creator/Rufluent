const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/carousel-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(let layout=0;layout<6;layout++){
  const images=layout===2||layout===5,wide=layout!==0&&layout!==3,overlay=layout>=3,expanded=layout===5;
  const id=tests.length,cfg={id,probe:true,scheme,rtl,images,wide,overlay,expanded,circular:wide,brand:wide,play:wide};
  const p=await browser.newPage({reducedMotion:"reduce",viewport:{width:400,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector(images?".fui-CarouselNavImageButton":".fui-CarouselNavButton");
  await p.waitForFunction(()=>document.querySelectorAll('.fui-CarouselNav button').length===4);
  await p.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
  await p.waitForTimeout(60);
  cfg.boxes=await p.evaluate(()=>Array.from(document.querySelectorAll('.fui-CarouselViewport,.fui-CarouselNavContainer,.fui-CarouselNav,button'),el=>{
   const {x,y,width,height}=el.getBoundingClientRect();
   return [el.classList[0],x,y,width,height];
  }));
  await p.screenshot({path:path.join(dir,id+'.png')});
  cfg.steps=[];
  const buttons=cfg.boxes.filter(b=>b[0].includes('Button'));
  for(const op of ['Tab',...(wide?['Tab','Tab']:[]),rtl?'ArrowLeft':'ArrowRight','Enter','End','Space','Home','Tab','Enter','Shift+Tab',-3,-1,-6,...(wide?[0,0]:[])]){
   if(typeof op==='number'){
    const [,x,y,w,h]=buttons.at(op);await p.mouse.click(x+w/2,y+h/2);
   }else await p.keyboard.press(op);
   await p.waitForTimeout(42);
   const state=await p.evaluate(()=>[Array.from(document.querySelectorAll('button')).indexOf(document.activeElement),window.carousel.activeIndex,window.events.join('-')]);
   cfg.steps.push({op,state});
  }
  tests.push(cfg);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
