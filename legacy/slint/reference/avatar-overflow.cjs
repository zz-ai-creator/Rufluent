const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright-core');
const {partitionAvatarGroupItems} = require('@fluentui/react-components');
const {Probe} = require('slint-ui').loadSource(`
 import {RAvatarGroup,RAvatarGroupPopover,AvatarPerson} from "../base/avatar.slint";
 export component Probe inherits Window {
   in property <[AvatarPerson]> people;
   in property <int> limit;
   in property <bool> pie;
   in property <bool> spread;
   in property <int> amount;
   in property <int> diameter;
   group := RAvatarGroup { members:root.people; max-inline:root.limit; pie:root.pie; spread:root.spread; }
   more := RAvatarGroupPopover { members:root.people; count:root.amount; size:root.diameter; overlay:root.pie; }
   out property <int> inline:group.inline-count;
   out property <int> overflow:group.overflow;
   out property <int> rows:more.row-count;
   out property <string> indicator:more.indicator-text;
 }`,path.join(__dirname,'avatar-overflow.slint'),{quiet:true,style:'fluent'});
const ui=new Probe();
const people=['Ada Lovelace','Grace Hopper','Alan Turing'].map(name=>({name}));
let checks=0;
for(const n of [0,1,2,3,4,5,6,7,12,99,100,105]){
 const items=Array.from({length:n},(_,i)=>people[i%3]);
 ui.people=items;
 for(const layout of ['spread','stack','pie'])for(const limit of [-1,0,1,2,3,5,6,10,100]){
  Object.assign(ui,{limit,pie:layout==='pie',spread:layout==='spread'});
  const {inlineItems,overflowItems}=partitionAvatarGroupItems({items,layout,maxInlineItems:limit});
  assert.deepEqual([ui.inline,ui.overflow],[inlineItems.length,overflowItems?.length??0],JSON.stringify({n,layout,limit}));
  checks++;
 }
}
console.log(checks,'partitions matched Fluent React');
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,AvatarGroup,AvatarGroupItem,AvatarGroupPopover} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.events=[];
 window.renderState=(mode,open)=>flushSync(()=>root.render(
  <FluentProvider key={mode} theme={webLightTheme}>
   <AvatarGroup>
    <AvatarGroupPopover open={mode==='controlled'?open:undefined} defaultOpen={mode==='default'}
      onOpenChange={(_,data)=>window.events.push(data.open)}>
     <AvatarGroupItem name="Grace Hopper"/>
    </AvatarGroupPopover>
   </AvatarGroup>
  </FluentProvider>));
 window.renderCase=({names,amount,diameter,pie})=>flushSync(()=>root.render(
  <FluentProvider theme={webLightTheme}>
   <AvatarGroup layout={pie?'pie':'spread'} size={diameter}>
    <AvatarGroupPopover count={amount} open>
     {names.map(name=><AvatarGroupItem key={name} name={name}/>)}
    </AvatarGroupPopover>
   </AvatarGroup>
  </FluentProvider>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try {
  const page=await browser.newPage({reducedMotion:'reduce'});
  await page.setContent('<!doctype html><div id="root"></div>');
  await page.addScriptTag({content:code});
  let cases=0;
  for(const pie of [false,true])for(const diameter of [20,24,32])
   for(const amount of [0,1,3,99,100,250])for(const n of [3,1]){
    const items=people.slice(0,n), names=items.map(p=>p.name);
    Object.assign(ui,{people:items,amount,diameter,pie});
    await page.evaluate(data=>{window.renderCase(data)}, {names,amount,diameter,pie});
    const list=page.getByRole('list');
    await list.waitFor({state:'visible',timeout:3000});
    assert.deepEqual(await list.locator('li').allTextContents().then(rows=>rows.map((s,i)=>s.endsWith(names[i]))),names.map(()=>true));
    assert.equal(ui.rows,await list.locator('li').count());
    assert.equal(ui.indicator,await page.locator('button').first().textContent());
    cases++;
   }
  console.log(cases,'live overflow indicators and row counts matched Fluent React');
  const state=(mode,open)=>page.evaluate(([mode,open])=>{window.renderState(mode,open)},[mode,open]);
  const check=async(visible,events)=>{
   await page.getByRole('list').waitFor({state:visible?'visible':'hidden',timeout:3000});
   assert.deepEqual(await page.evaluate(()=>window.events),events);
  };
  await state('controlled',false);
  await page.locator('button').click({timeout:3000});
  await check(false,[true]);
  await state('controlled',true);
  await check(true,[true]);
  await page.keyboard.press('Escape');
  await check(true,[true,false]);
  await page.mouse.click(600,400);
  await check(true,[true,false,false]);
  await state('controlled',false);
  await check(false,[true,false,false]);
  await state('default');
  await check(true,[true,false,false]);
  await page.mouse.click(600,400);
  await check(false,[true,false,false,false]);
  console.log('React controlled, default-open, Escape and outside dismissal passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
