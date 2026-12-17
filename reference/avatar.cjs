const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/avatar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'avatar.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({locale:"en-US",viewport:{width:1120,height:830}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const dark of [false,true])for(const shape of ['circular','square'])for(const active of ['unset','active','inactive']){
  await p.evaluate(args=>show(...args),[dark,shape,active]);await p.waitForTimeout(650);
  const name=[+dark,shape,active].join('-');
  await p.screenshot({path:path.join(dir,name+'.png')});
  const data=await p.locator('.fui-Avatar').evaluateAll(nodes=>nodes.map(n=>{
    const b=n.getBoundingClientRect(),c=n.querySelector('.fui-Avatar__initials,.fui-Avatar__icon');
    return [b.x,b.y,b.width,b.height,c.innerText,getComputedStyle(c).backgroundColor,getComputedStyle(c).fontSize];
  }));
  assert.equal(data.length,96);
  fs.writeFileSync(path.join(dir,name+'.json'),JSON.stringify(data));
  assert.equal(data[0][4],'A');assert.equal(data[1][4],'AL');assert.equal(data[28][4],'');
 }
 for(const dark of [0,1])for(const overflow of [0,1]){
  await p.evaluate(args=>show(...args),[dark,'circular','unset',overflow,true]);
  await p.locator('.fui-FluentProvider[dir="rtl"]').first().waitFor();
  await p.waitForTimeout(300);
  await p.screenshot({path:path.join(dir,`rtl-${dark}-${overflow}.png`)});
 }
 await p.evaluate(()=>show(false,'circular','unset',true));await p.waitForTimeout(750);
 const trigger=p.locator('.fui-AvatarGroupPopover__triggerButton').nth(2);
 assert.equal(await trigger.innerText(),'+2');
 await trigger.click();await p.waitForTimeout(550);
 const labels=p.locator('.fui-AvatarGroupItem__overflowLabel');
 assert.deepEqual(await labels.allInnerTexts(),['Ada Lovelace','Grace Hopper']);
 await p.screenshot({path:path.join(dir,'more.png')});
 await p.keyboard.press('Escape');await p.waitForTimeout(250);
 assert(await trigger.evaluate(e=>e===document.activeElement));
 }finally{await browser.close()}
})();
