const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const touch=process.argv.includes('--touch');
const pointer=process.argv.includes('--pointer');
const dir=path.resolve(__dirname,'../.local/channel-steps');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'channels.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const step of [7,2.5,40,1])for(const rtl of [false,true])for(const vertical of [false,true]){
  const c={step,rtl,vertical,steps:[]};
  const p=await browser.newPage({hasTouch:touch,viewport:{width:400,height:360}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  await p.evaluate(o=>show(o),c);
  await p.waitForSelector('input');
  const session=touch?await p.context().newCDPSession(p):null;
  const inputs=p.locator('input');
  for(let i=0;i<5;i++){
   const el=inputs.nth(i);
   assert.equal(await el.getAttribute('step'),String(step));
   if(touch){
    const box=await el.boundingBox();
    const length=vertical?box.height:box.width;
    const low=Math.round(8+(length-16)*0.07);
    const actions=[['Start',1],['End'],['Start',length-1],['Move',length/2],['Move',-12],['End'],
     ['Start',length/3],['Move',length+12],['Cancel'],['Start',length/2],['End'],
     ['Start',low],['End'],['Start',length/2],['End'],
     ['Start',length/2],['Move',low],['Cancel'],
     ['Start',length/2],['Move',low],['End']];
    let x,y;
    for(const [key,offset] of actions){
     if(offset!==undefined){
      x=Math.round(box.x+(vertical?box.width/2:offset));
      y=Math.round(box.y+(vertical?offset:box.height/2));
     }
     await session.send('Input.dispatchTouchEvent',{type:'touch'+key,
      touchPoints:offset===undefined?[]:[{x,y,id:0}]});
     await p.waitForTimeout(32);
     const state=await el.evaluate(e=>({value:Number(e.value),events:count,changes:channelEvents.splice(0),
       model:[current.h,current.s,current.v,current.a],focused:document.activeElement===e}));
     c.steps.push({i,key,x,y,...state});
    }
    continue;
   }
   if(pointer){
    const box=await el.boundingBox();
    const length=vertical?box.height:box.width;
    const low=Math.round(8+(length-16)*0.07);
    const actions=[['down',1],['move',24],['move',length/2],['move',length+18],
      ['move',length-8],['move',-16],['move',length*0.8],['up'],['down',length-1],
      ['up'],['down',low],['up'],['down',low],['up'],
      ['down',low],['move',length/2],['move',low],['up'],
      ['down',length/2],['move',low],['up']];
    for(const [key,offset] of actions){
     if(key!=='up')await p.mouse.move(box.x+(vertical?box.width/2:offset),box.y+(vertical?offset:box.height/2));
     if(key==='down')await p.mouse.down();
     if(key==='up')await p.mouse.up();
     const state=await el.evaluate(e=>({value:Number(e.value),events:count,changes:channelEvents.splice(0),
       model:[current.h,current.s,current.v,current.a],focused:document.activeElement===e}));
     c.steps.push({i,key,offset,length,...state});
    }
    continue;
   }
   await el.focus();
   const sweep=step===1&&!rtl&&!vertical&&i>0;
   for(const key of ['initial','ArrowUp','ArrowRight','End','ArrowUp','PageDown','PageUp','Home','ArrowLeft','ArrowDown','PageUp','End',...(sweep?['Home',...Array(100).fill('ArrowUp')]:[])]){
    if(key!=='initial')await p.keyboard.press(key);
    const state=await el.evaluate(e=>({value:Number(e.value),events:count,changes:channelEvents.splice(0),model:[current.h,current.s,current.v,current.a]}));
    c.steps.push({i,key,...state});
   }
  }
  console.log(step,rtl,vertical,c.steps.length);
  tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,touch?'touch.json':pointer?'pointer.json':'steps.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
