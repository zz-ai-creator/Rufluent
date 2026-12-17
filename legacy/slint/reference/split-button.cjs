const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const path=require('node:path');
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {SplitButton,Spinner,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.variants=({size,rtl,mode})=>flushSync(()=>root.render(
  <FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <SplitButton size={size} disabled={mode===6}
    primaryActionButton={[1,9,10].includes(mode)?null:{disabled:mode===3,disabledFocusable:mode===4,onClick:()=>window.actions.push('save')}}
    menuButton={[2,10].includes(mode)?null:{disabled:mode===5,disabledFocusable:mode===7,onClick:()=>window.actions.push('more')}}
    menuIcon={[8,9].includes(mode)?null:undefined}>Save</SplitButton>
  </FluentProvider>));
 window.renderButtons=cases=>flushSync(()=>root.render(<>
 {cases.map(({size,rtl,after,spinner,label},i)=>
  <FluentProvider key={i} dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <SplitButton size={size} iconPosition={after?'after':'before'}
    icon={<Spinner size={spinner}/>} primaryActionButton={{onClick:()=>window.actions.push('save')}}
    menuButton={{onClick:()=>window.actions.push('more')}}>{label||undefined}</SplitButton>
  </FluentProvider>)}
 </>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<!doctype html><div id="root"></div>');
  await page.addScriptTag({content:code});
  const cases=[];
  for(const rtl of [false,true])for(const after of [false,true])
   for(const label of ['Saving changes',''])for(const size of ['small','medium','large'])
    for(const spinner of ['extra-tiny','tiny','extra-small',undefined])cases.push({size,rtl,after,spinner,label});
  const boxes=await page.evaluate(cases=>{
   window.renderButtons(cases);
   return Array.from(document.querySelectorAll('.fui-SplitButton'),el=>{
    const b=el.getBoundingClientRect(),[a,m]=Array.from(el.querySelectorAll('button'),n=>n.getBoundingClientRect()),
      s=el.querySelector('.fui-Spinner__spinner').getBoundingClientRect();
    return [b.width,b.height,a.x-b.x,a.width,m.x-b.x,m.width,s.x-b.x,s.y-b.y,s.width,s.height];
   });
  },cases);
  await page.evaluate(()=>window.actions=[]);
  const buttons=page.locator('.fui-SplitButton').first().locator('button');
  for(const index of [0,1]){
   await buttons.nth(index).focus();
   for(const key of ['ArrowDown','Enter','Space'])await page.keyboard.press(key);
   assert.deepEqual(await page.evaluate(()=>window.actions),index?['save','save','more','more']:['save','save']);
  }
  assert.equal(await page.locator('.fui-SplitButton').first().getByRole('button',{name:'Saving changes',exact:true}).count(),2);
  const {Probe}=require('slint-ui').loadSource(`
   import {RSplitButton,ButtonSize} from "../base/fluent-buttons.slint";
   import {RSpinner,SpinnerSize} from "../base/spinner.slint";
   export component Probe inherits Window {
    in property <bool> rtl;
    in property <bool> after;
    in property <int> size;
    in property <int> spinner;
    in property <string> label;
    button := RSplitButton {
     width:self.preferred-width; height:self.preferred-height;
     size:[ButtonSize.small,ButtonSize.medium,ButtonSize.large][root.size];
     rtl:root.rtl; label:root.label; icon-slot:true; icon-after:root.after;
     ring := RSpinner {
      size:[SpinnerSize.extra-tiny,SpinnerSize.tiny,SpinnerSize.extra-small,SpinnerSize.medium][root.spinner];
      width:self.diameter; height:self.diameter; running:false;
     }
    }
    out property <[length]> metrics:[button.width,button.height,button.action-x,button.action-width,button.menu-x,button.menu-width,ring.absolute-position.x - button.absolute-position.x,
      ring.absolute-position.y - button.absolute-position.y,ring.width,ring.height];
   }`,path.join(__dirname,'split-button.slint'),{quiet:true,style:'fluent'});
  const ui=new Probe();
  let max=0;
  assert.equal(boxes.length,cases.length);
  for(const [index,c] of cases.entries()){
   Object.assign(ui,{rtl:c.rtl,after:c.after,label:c.label,size:Math.floor(index/4)%3,spinner:index%4});
   const actual=Array.from(ui.metrics);
   const error=Math.max(...actual.map((v,i)=>Math.abs(v-boxes[index][i])));
   max=Math.max(max,error);
   assert.ok(error<=1,JSON.stringify({c,actual,expected:boxes[index],error}));
  }
  const rows=[];
  for(const rtl of [false,true])for(const [scale,size] of ['small','medium','large'].entries())for(let mode=0;mode<11;mode++){
   const result=await page.evaluate(data=>{
    window.actions=[];
    window.variants(data);
    const el=document.querySelector('.fui-SplitButton');
    const b=el.getBoundingClientRect();
    const result=[b.width,b.height];
    let focus='';
    for(const [name,id] of [['primaryActionButton','A'],['menuButton','M']]){
     const btn=el.querySelector('.fui-SplitButton__'+name);
     if(!btn){result.push(-1,0);continue;}
     const rect=btn.getBoundingClientRect();
     result.push(Math.round(rect.x-b.x),rect.width);
     document.activeElement.blur();
     btn.focus();
     if(document.activeElement===btn)focus+=id;
     btn.click();
    }
    return [...result,focus||'-',window.actions.map(a=>a==='save'?'A':'M').join('')||'-'];
   },{size,rtl,mode});
   rows.push([Number(rtl),scale,mode,...result].join(' '));
  }
  const fs=require('node:fs'),folder=path.resolve(__dirname,'../.local/split-button');
  fs.mkdirSync(folder,{recursive:true});
  fs.writeFileSync(path.join(folder,'states.txt'),rows.join('\n'));
  console.log(cases.length,'SplitButton and spinner layouts passed, maximum difference',max);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
