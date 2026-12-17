const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const percent=process.env.CASCADE_SCALE||'100';
const dir=path.resolve(__dirname,'../.local/menu',percent);
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'cascade.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({deviceScaleFactor:Number(percent)/100,viewport:{width:640,height:320}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const trigger=p.getByRole('button'),menu=p.getByRole('menu');
 for(const rtl of [false,true])for(const edge of [false,true])for(const dark of [false,true]){
  const id=Number(dark)+2*Number(edge)+4*Number(rtl);
  await p.evaluate(([d,r,e])=>{document.documentElement.dir=r?'rtl':'ltr';renderMenu(d,r,e)},[dark,rtl,edge]);
  await p.waitForFunction(r=>document.querySelector('.fui-FluentProvider')?.dir===(r?'rtl':'ltr'),rtl);
  if(!edge){
  await trigger.press('ArrowDown');
  for(const [key,count,label] of [['ArrowDown',1,'Export'],['ArrowRight',2,'Image'],['ArrowDown',2,'Video'],['ArrowRight',3,'MP4'],['ArrowLeft',2,'Video'],['Escape',1,'Export'],['Escape',0,'File']]){
   await p.waitForTimeout(140);await p.keyboard.press(rtl&&key==='ArrowRight'?'ArrowLeft':rtl&&key==='ArrowLeft'?'ArrowRight':key);await p.waitForTimeout(180);
   assert.equal(await menu.count(),count);assert.equal(await p.evaluate(()=>document.activeElement.innerText),label);
  }
  }
  await trigger.click();
  for(const name of ['Export','Video']){await p.getByText(name,{exact:true}).hover();await p.waitForTimeout(1050)}
  const boxes=await menu.evaluateAll(xs=>xs.map(x=>{const b=x.getBoundingClientRect();return [b.x,b.y,b.width,b.height]}));
  const start=rtl!==edge?433:37;
  const scale=Number(percent)/100;
  const snap=v=>Math.round(v*scale)/scale;
  const middle=snap(start-5+(start===37?175:-175));
  const leaf=snap(middle+(rtl?-175:175));
  const midTop=snap(64+39);
  const expected=[[start,69,170,100],[middle+5,midTop+5,170,100],[leaf+5,snap(midTop+39)+5,170,66]];
  assert.equal(boxes.length,3);
  boxes.forEach(([x,y,w,h],i)=>{
   const [left,top,width,height]=expected[i];
   assert(Math.abs(w-width)<0.001 && Math.abs(h-height)<0.001);
   // CSS transforms can round a half pixel in either direction.
   assert(Math.abs(x-left)*scale<1.01 && Math.abs(y-top)*scale<1.01,JSON.stringify({id,boxes,expected}));
  });
  fs.writeFileSync(path.join(dir,'cascade-boxes-'+id+'.json'),JSON.stringify(boxes));
  assert.deepEqual(await trigger.boundingBox(),{x:start===37?32:512,y:32,width:96,height:32});
  await p.screenshot({path:path.join(dir,'cascade-react-'+id+'.png')});
  await p.getByText('WebM').click();assert.deepEqual(await p.evaluate(()=>chosen.splice(0)),['WebM']);
 }
 }finally{await browser.close()}
})();
