const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-scroll.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:640,height:320}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const trigger=p.getByRole('button'),menu=p.getByRole('menu');
 for(const dark of [false,true]){
  await p.evaluate(d=>renderMenu(d),dark);
  await trigger.press('ArrowDown');await p.waitForTimeout(600);
  for(const [key,expected] of [['ArrowRight','Grid'],['Space','Grid'],['ArrowDown','Live preview'],['Enter','Live preview'],['End','More'],['ArrowRight','Console'],['ArrowLeft','More'],['ArrowUp','Diagnostics'],['Enter','Diagnostics'],['Home','Grid']]){
   await p.waitForTimeout(150);await p.keyboard.press(key);await p.waitForTimeout(160);
   if(expected==='Grid'||expected==='More'){
    const second=await p.locator('.fui-MenuPopover').nth(1).evaluate(x=>[x.getBoundingClientRect().top,x.scrollTop,x.scrollHeight,x.clientHeight]);
    assert.deepEqual(second,[69,expected==='Grid'?0:308,496,188]);
   }
   const text=await p.evaluate(()=>document.activeElement.innerText);
   assert.equal(text,expected);
   if(key==='End'||expected==='Console'||key==='Home'){
    await p.waitForTimeout(450);
    const r=await p.evaluate(()=>{let e=document.activeElement,b=e.getBoundingClientRect(),a=e.closest('.fui-MenuPopover').getBoundingClientRect();return [b.y,b.bottom,a.y,a.bottom]});
    assert(r[0]>=r[2]-1&&r[1]<=r[3]+1);
    await p.screenshot({path:path.join(dir,'scroll-'+expected+'-'+Number(dark)+'.png')});
   }
  }
  for(const k of ['ArrowDown','ArrowDown','ArrowDown','Enter'])await p.keyboard.press(k);
  await p.waitForTimeout(400);
  assert.equal(await menu.count(),0);
  assert.deepEqual(await p.evaluate(()=>changes.splice(0)),[['view',['grid']],['live',[]],['mode',['night']]]);
 }
 }finally{await browser.close()}
})();
