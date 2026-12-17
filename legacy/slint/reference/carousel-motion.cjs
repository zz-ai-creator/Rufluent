const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/carousel');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const reset=process.argv.includes('--reset');
 for(const layout of (reset?["overlay-expanded"]:["inline-wide","overlay","overlay-wide","overlay-expanded"]))for(const rtl of [false,true]){
  const p=await browser.newPage({viewport:{width:400,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  const cfg={wide:layout!=="overlay",overlay:layout!=="inline-wide",expanded:layout==="overlay-expanded",rtl,circular:true,play:true,exercise:true};
  await p.evaluate(config=>show(config),cfg);
  await p.waitForSelector('.fui-CarouselNavButton');
  const start=layout==="overlay"?43:layout==="overlay-wide"?108:80;
  const y=cfg.expanded?110:cfg.overlay?172:72;
  const left=rtl?start:400-start,right=400-left;
  assert.equal(await p.evaluate(([x,y])=>!!document.elementFromPoint(x,y).closest(".fui-CarouselViewport"),[left,y]),true);
  await p.mouse.move(left,y);await p.mouse.down();
  for(let j=1;j<=12;j++){await p.mouse.move(left+(right-left)*j/12,y);await p.waitForTimeout(30)}
  await p.waitForTimeout(150);await p.mouse.up();
  await p.waitForTimeout(1200);
  const play=p.locator('.fui-CarouselAutoplayButton');
  const box=await play.boundingBox();
  const px=box.x+16,py=box.y+16;
  let mx=0,my=0;
  await play.click();
  if(reset){
   const manual=rtl?p.locator('.fui-CarouselNavButton').nth(2):p.locator('.fui-CarouselButton').last();
   const b=await manual.boundingBox();
   mx=b.x+b.width/2;my=b.y+b.height/2;
   await p.waitForTimeout(700);
   await manual.click();
   await p.waitForTimeout(730);
   assert.equal(await p.evaluate(()=>events.join('-')),'drag1-p-click2');
  }
  await p.waitForFunction(()=>events.some(s=>s.startsWith('autoplay')),null,{timeout:4000});
  await play.click();await p.waitForTimeout(1500);
  const log=await p.evaluate(()=>events.join('-'));
  console.log(rtl,log);
  tests.push({...cfg,layout,left,y,px,py,mx,my,log});
  await p.close();
 }
 fs.writeFileSync(path.join(dir,reset?'reset.json':'motion.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
