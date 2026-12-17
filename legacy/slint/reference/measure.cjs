const vmUtf8=require('../tools/utf8.cjs');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core');
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const dir=process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,'../.local/fluent');
(async()=>{
 const browser=await chromium.launch({channel:process.env.REFERENCE_BROWSER||'chrome',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1240,height:1060},deviceScaleFactor:1,reducedMotion:'reduce'});
 const errors=[];
 page.on('pageerror',err=>errors.push(err.message));
 page.setDefaultTimeout(4000);
 await page.goto(pathToFileURL(path.join(dir,'fluent.html')).href);
 await page.waitForSelector('#live',{timeout:6000});
 const assert=require('node:assert/strict');
 const tabs=page.locator('#live [role=tab]');
 await tabs.first().focus();
 for(const [key,focus,current] of vmUtf8.json(require('node:path').resolve(__dirname,'./keys.json'))){
   await page.keyboard.press(key);
   await page.waitForFunction(([f,c])=>{
     const list=document.querySelectorAll('#live [role=tab]');
     return list[f]===document.activeElement && list[c].getAttribute('aria-selected')==='true';
   },[focus,current],{timeout:1500});
 }
 await page.keyboard.press('Tab');
 assert.equal(await page.evaluate(()=>document.activeElement.closest('[data-control]')?.dataset.control),'14');
 const input=page.locator('#live [data-control="4"] input');
 await input.focus();
 await page.keyboard.press('a');
 await page.keyboard.press('Enter');
 assert.equal(await input.inputValue(),'a');
 await page.reload();
 await page.waitForSelector('#live',{timeout:6000});
 console.log('React keyboard and input checks passed');
 const results={},regions={};
 const record=async(live,dark,selectors)=>{
   const outer=await live.boundingBox();
   for(const [name,selector] of Object.entries(selectors)){
     const box=await live.locator(selector).first().boundingBox();
     (regions[dark]??={})[name]=[box.x-outer.x,box.y-outer.y,box.width,box.height].map(Math.round);
   }
 };
 const read=loc=>loc.evaluate(row=>{
  const pick=(e,p)=>{let s=getComputedStyle(e,p);return [s.width,s.height,s.backgroundColor,s.color,s.borderTopColor,s.borderBottomColor,s.borderRadius,s.fontSize,s.fontWeight,s.padding,s.outline,s.boxShadow]};
  return Object.fromEntries([row.firstElementChild,...row.querySelectorAll('[class*="__"]')].filter(e=>e&&typeof e.className==='string').flatMap(e=>{
    const key=e.className.split(' ')[0];
    return [[key,pick(e)],...['::before','::after'].filter(p=>!['none','normal'].includes(getComputedStyle(e,p).content)).map(p=>[key+p,pick(e,p)])]
  }))
 });
 for(const dark of [0,1]){
  if(dark)await page.getByText('Dark',{exact:true}).click();
  const more=page.locator('#priority'), live=page.locator('#priority-live');
  await live.screenshot({path:path.join(dir,'extra-'+dark+'-0.png')});
  await record(live,dark,{Input:'.fui-Input',Textarea:'.fui-Textarea',Slider:'.fui-Slider',SpinButton:'.fui-SpinButton',Combobox:'.fui-Combobox',Dropdown:'.fui-Dropdown',Menu:'button:has-text("File menu")',Popover:'button:has-text("Show details")'});
  await live.locator('textarea').fill('a\nb');
  assert.equal(await live.locator('textarea').inputValue(),'a\nb');
  await live.locator('textarea').fill('');
  await live.getByRole('combobox',{name:'Choose an asset'}).click();await page.keyboard.type('oc');
  await page.getByRole('option',{name:'Ocean'}).click();
  await live.getByRole('combobox',{name:'Select layers'}).click();
  await page.getByText('Face',{exact:true}).click();
  await page.getByText('Hair',{exact:true}).click();
  await page.keyboard.press('Escape');
  await live.getByRole('button',{name:'Show details'}).click();
  await page.getByText('Preview quality',{exact:true}).waitFor();
  await page.keyboard.press('Escape');
  await more.getByRole('tab',{name:'Tree and data grid'}).click();
  await live.getByRole('grid').waitFor();
  await live.screenshot({path:path.join(dir,'extra-'+dark+'-1.png')});
  await record(live,dark,{Tree:'.fui-Tree',DataGrid:'.fui-DataGrid'});
  await live.getByText('Scene',{exact:true}).click();
  await live.getByText('Studio',{exact:true}).waitFor({state:'hidden'});
  await more.getByRole('tab',{name:'Inputs and overlays'}).click();
  await page.evaluate(()=>window.scrollTo(0,0));
  for(const off of [0,1]){
   if(off)await page.getByText('Disabled',{exact:true}).click();
   for(const d of [1,0,2]){
    await page.getByRole('tab',{name:['Small','Medium','Large'][d]}).click();
    await page.mouse.move(1,1);await page.waitForTimeout(220);
    const id=[dark,off,d].join('-'),live=page.locator('#live');
    await live.screenshot({path:path.join(dir,'react-'+id+'.png'),animations:'disabled'});
    if(!off&&d===1)await page.locator('.matrix').screenshot({path:path.join(dir,'comparison-'+id+'.png'),animations:'disabled'});
    const m=results[id]=[];
    for(let i=0;i<15;i++){
      const r=page.locator('[data-control="'+i+'"]'),obj={normal:await read(r)};m.push(obj);
      if(!off&&d===1&&i<11){
       const b=await r.boundingBox();await page.mouse.move(b.x+30,b.y+24);await page.waitForTimeout(110);
       obj.hover=await read(r);await page.mouse.down();await page.waitForTimeout(110);obj.press=await read(r);
       await page.mouse.move(1,1);await page.mouse.up();await page.keyboard.press('Escape');
      }
    }
   }
  }
  await page.getByText('Disabled',{exact:true}).click();
 }
 await page.getByRole('button',{name:'Open dialog'}).click({timeout:3000});
 await page.getByRole('dialog').waitFor({timeout:3000});
 await page.keyboard.press('Escape');
 await page.getByRole('dialog').waitFor({state:'hidden',timeout:3000});
 assert.deepEqual(errors,[]);
 fs.writeFileSync(path.join(dir,'regions.json'),JSON.stringify(regions));
 fs.writeFileSync(path.join(dir,'metrics.json'),JSON.stringify(results));
 console.log('Measured',Object.keys(results).length,'profiles ·',browser.version());
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
