const {chromium}=require('playwright-core');
const {execFileSync}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../.local');
const search=process.argv.includes('--search');
const single=search?'search':process.argv.includes('--single');
const suite=search?'search-dpi':single?'input-dpi':'textarea-dpi';
async function run(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'text-fields.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  for(const dpi of [100,125,150,175,200]){
   const dir=path.join(root,suite,String(dpi));
   fs.mkdirSync(dir,{recursive:true});
   const page=await browser.newPage({viewport:{width:single?1152:960,height:600},deviceScaleFactor:dpi/100});
   await page.setContent('<body style="margin:0"><div id="root"></div>');
   await page.addScriptTag({content:code});
   for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
    const id=2*scheme+Number(rtl);
    await page.evaluate(([s,r,m])=>window.gallery(s,r,m),[scheme,rtl,single]);
    await page.evaluate(()=>document.fonts.ready);
    const boxes=await page.locator(search?'.fui-SearchBox':single?'.fui-Input':'.fui-Textarea').evaluateAll(nodes=>nodes.map(n=>{
     const {left,top,right,bottom}=n.getBoundingClientRect();
     return [left,top,right,bottom].map(v=>Math.round(v*devicePixelRatio));
    }));
    fs.writeFileSync(path.join(dir,id+'.json'),JSON.stringify(boxes));
    await page.screenshot({path:path.join(dir,id+'.png')});
   }
   await page.addStyleTag({content:'*,*::after{transition:none!important;caret-color:transparent!important}'});
   for(const id of [0,3,12,15]){
    await page.evaluate(([i,m])=>window.gallery(Math.floor(i/2),Boolean(i%2),m),[id,single]);
    for(const item of search?[0,1,2,3,5,7,25,31]:single?[1,5,7,25,31]:[1,5,7,25]){
     const x=Math.floor(item/6)*192,y=item%6*100;
     const shot=state=>page.screenshot({clip:{x,y,width:192,height:100},path:path.join(dir,[id,item,state].join('-')+'.png')});
     await page.mouse.move(x+90,y+26);
     await shot('hover');
     await page.mouse.down();
     await shot('press');
     await page.mouse.up();
     await shot('focus');
     await page.mouse.move(2,2);
     await shot('outside');
    }
   }
   await page.close();
  }
 }finally{await browser.close()}
}
function native(){
 for(const dpi of [100,125,150,175,200]){
  execFileSync(path.join(root,'text-cargo/debug/'+suite+'.exe'),[path.join(root,suite,String(dpi))],
   {windowsHide:true,timeout:55000,env:{...process.env,RUFLUENT_BACKGROUND_TEST:'1',SLINT_BACKEND:'winit-skia-software',SLINT_SCALE_FACTOR:String(dpi/100)}});
 }
}
(process.argv.includes('--replay')?Promise.resolve():run()).then(native).catch(e=>{console.error(e);process.exitCode=1});
