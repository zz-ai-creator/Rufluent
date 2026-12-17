const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toolbar-stack');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar-radio.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const states=process.argv.includes('--states');
 for(const dpi of [1,1.25,1.5,2]){
  const p=await browser.newPage({deviceScaleFactor:dpi,viewport:{width:480,height:240},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
   const scale=scheme%3,id=tests.length;
   const c={id,scheme,rtl,scale,dpi,size:['small','medium','large'][scale]};
   await p.evaluate(o=>{document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},c);
   await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
   c.boxes=await p.evaluate(o=>show(o),c);
   c.metrics=await p.evaluate(()=>Array.from(document.querySelectorAll('button')).slice(3).map(b=>{
    const style=getComputedStyle(b),icon=b.querySelector('svg').getBoundingClientRect();
    const r=document.createRange();r.selectNodeContents(b.lastChild);
    const t=r.getBoundingClientRect();
    return {icon:[icon.x,icon.y,icon.width,icon.height],text:[t.x,t.y,t.width,t.height],font:style.font,line:style.lineHeight};
   }));
   assert.equal(c.boxes.length,7);
   await p.screenshot({path:path.join(dir,id+'.png'),animations:'disabled'});
   if(states){
    const snap=async(name,index)=>{
     await p.waitForTimeout(100);
     const state=await p.evaluate(i=>{
      const b=document.querySelectorAll('button')[i],s=getComputedStyle(b);
      return {focus:document.activeElement===b,hover:b.matches(':hover'),down:b.matches(':active'),fill:s.backgroundColor,ink:s.color};
     },index);
     c.states.push({name,index,...state});
     await p.screenshot({path:path.join(dir,id+'-'+name+'.png'),animations:'disabled'});
    };
    c.states=[];
    const move=async i=>{const [,x,y,w,h]=c.boxes[i];await p.mouse.move(x+w/2,y+h/2)};
    await p.keyboard.press('Tab');await snap('selected',0);
    await p.keyboard.press(rtl?'ArrowLeft':'ArrowRight');await snap('focus',1);
    await p.keyboard.press('Tab');await snap('command',3);
    await p.keyboard.down('Space');await snap('space',3);await p.keyboard.up('Space');
    await move(4);await snap('hover',4);
    await p.mouse.down();await snap('pressed',4);await p.mouse.up();
    await move(6);await snap('disabled',6);
    await p.mouse.move(1,1);
   }
   tests.push(c);
  }
  await p.close();
 }
 fs.writeFileSync(path.join(dir,states?'states.json':'tests.json'),JSON.stringify(tests,null,2),'utf8');
 }finally{await browser.close()}
})();
