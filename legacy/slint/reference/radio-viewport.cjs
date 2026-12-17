const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const scale=Number(process.env.SLINT_SCALE_FACTOR||1);
const dir=path.resolve(__dirname,'../.local/radio-viewport'+(scale===1?'':'-'+Math.round(scale*100)));
fs.mkdirSync(dir,{recursive:true});
const count=process.argv.includes('--large')?4097:257;
const code=require('esbuild').buildSync({absWorkingDir:__dirname,stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,RadioGroup,Radio} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.start=(rtl)=>root.render(<FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme} key={String(rtl)}>
 <RadioGroup aria-label="Choices" style={{width:240,height:160,overflowY:'auto',scrollbarWidth:'none'}}>
 {Array.from({length:${count}},(_,i)=><Radio key={i} value={String(i)} label={'Item '+i} disabled={![0,1,4,5,${Math.floor(count/2)},${count-1}].includes(i)}/>)}
 </RadioGroup></FluentProvider>);`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({deviceScaleFactor:scale,viewport:{width:240,height:160}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  const results=[];
  for(const rtl of [false,true]){
   await p.evaluate(r=>start(r),rtl);
   await p.locator('[dir="'+(rtl?'rtl':'ltr')+'"] input').last().waitFor({state:'attached'});
   const metadata=await p.evaluate(()=>{
    const group=document.querySelector('[role=radiogroup]');
    return {name:group.getAttribute('aria-label'),rows:[...group.querySelectorAll('input')].map(el=>({
     label:el.closest('.fui-Radio').innerText.trim(),disabled:el.disabled,value:el.value
    }))};
   });
   assert.equal(metadata.rows.length,count);
   fs.writeFileSync(path.join(dir,'options-'+count+'-'+rtl+'.json'),JSON.stringify(metadata));
   for(const key of ['Tab','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowUp',
     'wheel:-200000','click:48','wheel:109','click:67','wheel:256','ArrowUp','wheel:200000','click:142','delayed:ArrowUp']){
    if(key.startsWith('wheel:')){
     await p.mouse.move(120,70);
     await p.mouse.wheel(0,Number(key.split(':')[1]));
    }else if(key.startsWith('click:')){
     await p.mouse.click(rtl?224:16,Number(key.split(':')[1]));
     await p.mouse.move(120,70);
    }else if(key.startsWith('delayed:')){
     await p.waitForTimeout(1100);
     await p.keyboard.press(key.split(':')[1]);
    }else await p.keyboard.press(key);
    await p.waitForTimeout(150);
    const frame=await p.evaluate(()=>{
     const group=document.querySelector('[role=radiogroup]');
     const e=document.activeElement;
     return {ring:e.closest(".fui-Radio").hasAttribute("data-fui-focus-within"),index:Number(e.value),checked:document.querySelector('input:checked')?.value||'',top:group.scrollTop,height:group.scrollHeight,y:e.closest('.fui-Radio').getBoundingClientRect().y};
    });
    assert(Math.abs(frame.height-count*32-2)<=1);
    await p.screenshot({path:path.join(dir,'react-'+count+'-'+results.length+'.png')});
    results.push({rtl,key,...frame});
   }
  }
  console.table(results);
  fs.writeFileSync(path.join(dir,'react-'+count+'.json'),JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
