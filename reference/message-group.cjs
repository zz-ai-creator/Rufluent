const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/message-group');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'message-group.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const mode of [0,1,2]){
   const c={id:tests.length,dark,both:mode!==0,reduced:mode===2};
   const p=await browser.newPage({viewport:{width:480,height:232},reducedMotion:c.reduced?'reduce':'no-preference'});
   await p.setContent('<body style="margin:0"><div id="root"></div>');
   await p.addScriptTag({content:code});
   await p.evaluate(o=>show(o),c);
   const save=async (name,n)=>{
     await p.mouse.move(2,2);
     await p.waitForTimeout(330);
     assert.equal(await p.locator('.fui-MessageBar').count(),n);
     await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
   };
   const motion=()=>p.evaluate(()=>document.querySelector('.fui-MessageBar').getAnimations().map(a=>{
     const {duration,easing}=a.effect.getTiming();
     return {duration,easing,frames:a.effect.getKeyframes().map(({opacity,translate})=>({opacity,translate}))};
   }));
   await save('base',3);
   await p.mouse.click(435,66);
   await p.waitForTimeout(55);c.exit=await motion();
   await save('removed',2);
   await p.mouse.click(60,196);
   await p.waitForTimeout(55);c.enter=await motion();
   await save('restored',3);
   tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
