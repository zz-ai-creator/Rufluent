const schemes=Array.from({length:9},(_,i)=>i);
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const alpha=process.argv.includes('--alpha');
const scale=Number(process.env.SLINT_SCALE_FACTOR||1);
const dir=path.resolve(__dirname,(alpha?'../.local/image-alpha':'../.local/image')+(scale===1?'':'-'+Math.round(scale*100)));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'image.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({deviceScaleFactor:scale,viewport:{width:840,height:708}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const data=await p.evaluate(async alpha=>{
   await show({scheme:0});
   const canvas=document.createElement('canvas');
   canvas.width=160;canvas.height=96;
   canvas.getContext('2d').drawImage(document.images[0],0,0);
   if(alpha){
    const ctx=canvas.getContext('2d');
    ctx.clearRect(0,0,160,32);
    ctx.globalCompositeOperation='destination-out';
    ctx.fillStyle='rgba(0,0,0,0.5)';
    ctx.fillRect(0,32,160,32);
   }
   return window.bitmap=canvas.toDataURL('image/png');
 },alpha);
 fs.writeFileSync(path.join(dir,'landscape.png'),Buffer.from(data.split(',')[1],'base64'));
 for(const bitmap of alpha?[true]:[false,true])for(const rtl of [false,true])for(const scheme of schemes)for(const bordered of [false,true])for(const shadow of [false,true]){
   const c={id:tests.length,scheme,bordered,shadow,rtl,bitmap,alpha};
   c.boxes=await p.evaluate(o=>show(o),c);
   assert.equal(c.boxes.length,25);
   c.boxes.forEach((box,i)=>assert.equal(box.position,i<20?'50% 50%':rtl?'100% 0%':'0% 0%'));
   assert.equal(await p.getByRole("img",{name:'Mountain lake'}).count(),25);
   await p.screenshot({path:path.join(dir,'react-'+c.id+'.png')});
   tests.push(c);
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
