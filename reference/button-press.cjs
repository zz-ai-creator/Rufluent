const {chromium}=require('playwright-core');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const size=process.argv[2]??'medium',row=['small','medium','large'].indexOf(size);
assert(row>=0);
const dpi=Number(process.argv[3]??100);
assert([100,125,150].includes(dpi));
const dir=path.resolve(__dirname,'../.local/button-press'+(dpi===100?'':'-'+dpi)+(row===1?'':'-'+size));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'button-focus.jsx')],
 write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const tests=[];
  for(const scheme of [0,1,2,3,4,5,6,7,8]){
   const p=await browser.newPage({viewport:{width:720,height:504},deviceScaleFactor:dpi/100});
   await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
   await p.addScriptTag({content:code});
   await p.evaluate(scheme=>show({scheme,iconOnly:false}),scheme);
   await p.addStyleTag({content:'button{transition:none!important}'});
   const steps=[];
   let index=-1;
   for(let col=0;col<5;col++){
    const button=p.locator('button').nth(5*row+col);
    const {x,y,width,height}=await button.boundingBox();
    const center=[x+width/2,y+height/2],outside=[144*col+3,56*row+28];
    for(const [key,target] of [['move',center],['down',center],['move',outside],['move',center],['up',center],
      ['Escape'],['down',center],['move',outside],['move',center],['up',center]]){
     if(target){
      await p.mouse.move(...target);
      if(key==='down')await p.mouse.down();
      if(key==='up')await p.mouse.up();
     }else{await p.keyboard.press(key);index=5*row+col}
     if(key==='Escape')await button.evaluate(el=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
     const state=await button.evaluate(el=>[el.matches(':active'),el.matches(':hover:active,:active:focus-visible')]);
     const clip={x:144*col,y:56*row,width:144,height:56};
     await p.screenshot({clip,path:path.join(dir,'react-'+scheme+'-'+steps.length+'.png')});
     const rect=await button.boundingBox();
     const [radius,stroke]=await button.evaluate(el=>[getComputedStyle(el).borderTopLeftRadius,getComputedStyle(el).borderTopWidth].map(parseFloat));
     steps.push({key,target,index,col,state,radius,stroke,box:[rect.x-clip.x,rect.y-clip.y,rect.width,rect.height]});
    }
   }
   assert.equal(steps.length,50);
   tests.push({dpi,size,scheme,id:scheme,steps});
   await p.close();
  }
  fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
