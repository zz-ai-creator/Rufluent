const schemes=Array.from({length:9},(_,i)=>i);
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const {dir,scale}=require('./slider-scale.cjs');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'slider.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({deviceScaleFactor:scale,viewport:{width:640,height:336}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const scheme of schemes)for(const rtl of [false,true]){
   const c={id:tests.length,scheme,rtl,scale};
   await p.evaluate(o=>show(o),c);
   await p.mouse.move(1,1);
   await p.mouse.click(1,1);
   await p.waitForTimeout(65);
   assert.equal(await p.getByRole('slider').count(),16);
   c.boxes=await p.locator('.fui-Slider').evaluateAll(list=>list.map(item=>[item,...['rail','thumb','input'].map(name=>item.querySelector('.fui-Slider__'+name))].map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect();
    return [x,y,width,height];
   })));
   c.frames={};
   const snap=async name=>{
    c.frames[name]=await p.locator('.fui-Slider__thumb').evaluateAll(els=>els.map(el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [x,y,width,height];
    }));
    await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
   };
   await snap('base');
   c.steps=[];
   const step=async action=>{
    if(typeof action==='string')await p.keyboard.press(action);
    else {
     const [op,x,y]=action;
     await p.mouse.move(x,y);
     if(op==='down'||op==='click')await p.mouse.down();
     if(op==='up'||op==='click')await p.mouse.up();
    }
    const state=await p.evaluate(()=>({values:Array.from(document.querySelectorAll('input'),el=>Number(el.value)),count:window.events.length,focus:Array.from(document.querySelectorAll('input')).indexOf(document.activeElement)}));
    c.steps.push({action,...state});
   };
   for(const index of [0,1,2,3,4,5,8,9,10,11,12,13]){
    await step('Tab');
    assert.equal(c.steps.at(-1).focus,index);
    if([0,9].includes(index))await snap('focus'+index);
    for(const k of ['Home','ArrowRight','ArrowLeft','ArrowUp','ArrowDown','PageUp','PageDown','End','ArrowDown','Home'])await step(k);
   }
   for(const [i,box] of c.boxes.entries()){
    const [x,y,w,h]=box[3];
    const pos=t=>i<8?[Math.round(x+t*w),y+h/2]:[x+w/2,Math.round(y+t*h)];
    await step(['click',...pos(.33)]);
    await step(['down',...pos(.6)]);
    if(i===4||i===11)await snap('press'+i);
    await step(['move',...pos(.8)]);
    await step(['up',...pos(.9)]);
   }
   await p.mouse.move(1,1);
   await snap('final');
   tests.push(c);
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
