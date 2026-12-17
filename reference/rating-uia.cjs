const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/rating-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({absWorkingDir:__dirname,stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,Rating} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.loadCase=(rtl,controlled,wrapped)=>{
  window.events=[];
  root.render(<FluentProvider key={String(rtl)+controlled+wrapped} dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   {[true,false].map(half=>{
    const initial=half?3.5:0;
    const name=half?'Score':'Rank';
    return <Rating key={name} aria-label={name} name={name}
      style={{position:'absolute',left:16,top:half?16:wrapped?116:72,width:wrapped?61:undefined}}
      step={half?0.5:1} max={half?5:4} size="extra-large"
      itemLabel={half?undefined:v=>'评分 '+v}
      {...(controlled?{value:initial}:{defaultValue:initial})}
      onChange={(_,d)=>events.push(name+'='+d.value)}/>;
   })}
  </FluentProvider>);
 };`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 const cases=[];
 try{
  const p=await browser.newPage({viewport:{width:240,height:192}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const wrapped of [false,true])for(const rtl of [false,true])for(const controlled of [false,true]){
   await p.evaluate(args=>loadCase(...args),[rtl,controlled,wrapped]);await p.waitForTimeout(150);
   const steps=[];
   for(const action of ['Tab','ArrowRight','ArrowDown','Space',wrapped?'click 30 157':'click 30 85','ArrowUp','ArrowLeft','Space',wrapped?(rtl?'click 70 85':'click 22 85'):'click 22 29','ArrowLeft','select 2.5','select 2.5','select 评分 2']){
    if(action.startsWith('click'))await p.mouse.click(...action.split(' ').slice(1).map(Number));
    else if(action.startsWith('select ')){
     await p.getByRole('radio',{name:action.slice(7),exact:true}).click({force:true});
    }else await p.keyboard.press(action);
    const state=await p.evaluate(()=>({
     groups:[...document.querySelectorAll('[role=radiogroup]')].map(g=>g.getAttribute('aria-label')),
     rows:[...document.querySelectorAll('input')].map(e=>{
      const {x,y,width,height}=e.getBoundingClientRect();
      return [e.getAttribute('aria-label'),!e.disabled,e.checked,+e.value,[x,y,width,height]];
     }),
     focused:document.activeElement.getAttribute('aria-label'),events:events.join(',')
    }));
    assert.equal(state.rows.length,14);
    assert(state.focused);
    steps.push({action,...state});
   }
   if(wrapped){
    const boxes=steps[0].rows.map(row=>row[4]);
    assert.equal(new Set(boxes.slice(0,10).map(b=>b[1])).size,3);
    assert.equal(new Set(boxes.slice(10).map(b=>b[1])).size,2);
   }
   cases.push({rtl,controlled,wrapped,steps});
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(cases));
 console.log(cases.length,'React rating traces');
})().catch(e=>{console.error(e);process.exitCode=1});
