const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const burst=process.argv.includes('--burst');
const multi=process.argv.includes('--multi');
const dir=path.resolve(__dirname,multi?'../.local/combo-multi-items':'../.local/combo-items');
fs.mkdirSync(dir,{recursive:true});
const file=path.join(dir,burst?'burst-chrome.json':'chrome.json');
const prefix=Array.from({length:64},(_,i)=>String.fromCodePoint(0x4e00+i)).join('');
const updates=[prefix+'abc',[...prefix].reverse().join('')+'abc',prefix+'abc'];
const script=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Combobox,Dropdown,Option} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=({id,button,manual,initial,selected})=>{
  const Control=button?Dropdown:Combobox;
  window.log=[];
  function Sample(){
   const [list,setList]=React.useState('abc');
   window.replaceList=s=>flushSync(()=>setList(s));
   return <Control multiselect={${multi}} aria-label="Choice" defaultOpen={initial} disableAutoFocus={manual}
    defaultSelectedOptions={selected?(${multi}?['c','b']:['b']):[]} onOptionSelect={(_,d)=>window.log.push(d.optionValue)}>
    {[...list].map(v=>{const value=v.toLowerCase();return <Option key={value} id={'opt-'+value} value={value}>{v===value?v.toUpperCase():v+'!'}</Option>})}
   </Control>
  }
  flushSync(()=>root.render(<FluentProvider key={id} theme={webLightTheme}><Sample/></FluentProvider>));
 };
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function capture(){
 const browser=await chromium.launch({channel:'chrome'}),cases=[];
 try{
  const p=await browser.newPage({viewport:{width:400,height:340}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:script});
  for(const button of [false,true])for(const manual of [false,true])for(const initial of [false,true])for(const selected of [false,true]){
   const c={id:cases.length,button,manual,initial,selected,steps:[]};
   await p.evaluate(c=>show(c),c);
   const trigger=p.locator('[role=combobox]');
   await trigger.focus();
   const keys=multi?['start',...initial?[]:['ArrowDown'],'ArrowDown','Enter','list:cab','list:caB','list:ca','list:','list:bac','ArrowDown','Enter','list:cba','list:opqrstuvbca','list:abc','Escape','ArrowDown','Escape']:['start',...initial?[]:['ArrowDown'],'list:ijklmnopcab','list:cab','list:ca','list:','list:bac','Escape','ArrowDown','ArrowDown','list:acb','Enter','list:cba','ArrowDown','list:opqrstuvbca','list:abc','Escape'];
   // Preserve model identity. Replace individual values and restore a
   // previously missing key without changing the number of rows.
   const patch=['insert:0:x','remove:0','set:1:y','set:1:b','remove:0','insert:0:a','set:0:z','set:0:a'];
   keys.splice(keys.indexOf('list:abc')+1,0,...patch);
   if(burst)keys.splice(0,keys.length,'start',...initial?[]:['ArrowDown'],'ArrowDown','burst','Escape');
   let model='abc';
   for(const key of keys){
    if(key==='burst'){
     await p.evaluate(updates=>updates.forEach(s=>replaceList(s)),updates);
     await p.keyboard.press('ArrowUp');
     await p.keyboard.press('Enter');
    }else if(key.includes(':')){
     const [op,index,v]=key.split(':');
     if(op==='list')model=index;
     else{
      const values=[...model];
      values.splice(Number(index),op==='insert'?0:1,...(v||''));
      model=values.join('');
     }
     await p.evaluate(s=>replaceList(s),model);
    }
    else if(key!=='start')await p.keyboard.press(key);
    await p.waitForTimeout(45);
    const expected=await trigger.evaluate(el=>[el.getAttribute('aria-expanded')==='true',
      document.getElementById(el.getAttribute('aria-activedescendant'))?.textContent||'',
      el.value||el.textContent||'',
      [...document.querySelectorAll('[role=option][aria-selected=true],[role=menuitemcheckbox][aria-checked=true]')].map(o=>o.textContent).join(''),window.log.join('')]);
    c.steps.push({key,expected});
   }
   cases.push(c);
  }
 }finally{await browser.close()}
 fs.writeFileSync(file,JSON.stringify(cases,null,2));
 return cases;
}
async function run(){
 const cases=process.argv.includes('--native')?JSON.parse(fs.readFileSync(file,'utf8')):await capture();
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui'),wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const probes=['REditableCombobox','RFluentDropdown'].map(type=>slint.loadSource(`
 import { ${type}, ListOption } from "../base/combobox.slint";
 export component Probe inherits Window {
  width:400px; height:340px;
  in property<bool> initial;
  in property<bool> manual;
  in property<bool> selected;
  in property<[ListOption]> rows;
  out property<string> active: box.active-index < 0 ? "" : rows[box.active-index].text;
  public function checked(i:int) -> bool { return box.checked(i); }
  out property<string> displayed: box.value;
  out property<bool> expanded: box.open;
  out property<string> log;
  out property<string> up: Key.UpArrow;
  out property<string> down: Key.DownArrow;
  out property<string> enter-key: Key.Return;
  out property<string> escape: Key.Escape;
  public function enter() { box.focus(); }
  box := ${type} {
   width:280px; items: root.rows;
   ${multi?'multiselect:true; value-selection:true; default-selected-options: root.selected ? ["c","b"] : [];':'default-selected-value: root.selected ? "b" : "";'}
   disable-auto-focus:root.manual; default-open:root.initial;
   option-select(i,v,on) => { root.log += v; }
  }
 }`,path.resolve(__dirname,'combo-items.slint'),{style:'fluent',quiet:true}).Probe);
 const rows=s=>[...s].map(v=>({value:v.toLowerCase(),text:v!==v.toLowerCase()?v+'!':v.toUpperCase(),disabled:false,selected:false,group:''}));
 const errors=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const c of cases){
   const Probe=probes[Number(c.button)];
   const ui=new Probe({manual:c.manual,initial:c.initial,selected:c.selected,rows:new slint.ArrayModel(rows('abc'))});
   ui.show();
   try{
    await wait(50);ui.enter();
    for(const step of c.steps){
     if(step.key==='burst'){
      for(const s of updates)ui.rows=new slint.ArrayModel(rows(s));
      for(const text of [ui.up,ui.enter_key])for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
     }else if(step.key==='list:caB')ui.rows.setRowData(2,rows('B')[0]);
     else if(step.key.startsWith('list:'))ui.rows=new slint.ArrayModel(rows(step.key.slice(5)));
     else if(step.key.includes(':')){
      const [op,index,v]=step.key.split(':');
      if(op==='set')ui.rows.setRowData(Number(index),rows(v)[0]);
      else if(op==='insert')ui.rows.splice(Number(index),0,rows(v)[0]);
      else if(op==='remove')ui.rows.remove(Number(index),1);
      else throw Error(op);
     }
     const text={ArrowDown:ui.down,Escape:ui.escape,Enter:ui.enter_key}[step.key];
     if(text)for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
     await wait(step.key==='burst'?250:40);
     step.actual=[ui.expanded,ui.active,ui.displayed,Array.from({length:ui.rows.rowCount()},(_,i)=>ui.checked(i)?ui.rows.rowData(i).text:"").join(""),ui.log];
     if(JSON.stringify(step.expected)!==JSON.stringify(step.actual))errors.push([c.id,step]);
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(path.join(dir,burst?'burst-result.json':'result.json'),JSON.stringify(cases,null,2));
 console.log(cases.length,'cases',errors.length,'differences',JSON.stringify(errors.slice(0,3)));
 assert.equal(cases.length,16);assert.equal(cases.flatMap(c=>c.steps).length,burst?72:392);assert.equal(errors.length,0);
}
run().catch(e=>{console.error(e);process.exitCode=1});
