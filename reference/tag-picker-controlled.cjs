const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const combo=process.argv.includes('--combo');
const dir=path.resolve(__dirname,combo?'../.local/combo-controlled':'../.local/tag-picker-controlled');
fs.mkdirSync(dir,{recursive:true});
const source=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Combobox,Dropdown,Option,TagPicker,TagPickerInput,TagPickerButton,TagPickerControl,TagPickerList,TagPickerOption} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=({id,mode,button,initial,manual})=>{
  window.log='';window.pending=[];
  const Trigger=button?TagPickerButton:TagPickerInput;
  function Picker(){
   const [open,setOpen]=React.useState(initial);
   window.host=key=>flushSync(()=>setOpen(key==='latest'?window.pending.pop():key==='ack'?window.pending.shift():key==='open'));
   const props={disableAutoFocus:manual,...(mode==='free'?{defaultOpen:initial}:{open}),
    onOpenChange:(_,data)=>{window.log+=data.open?'+':'-';if(mode==='delay')window.pending.push(data.open);if(mode==='accept')setOpen(data.open)}};
   if(${combo}){
    const Control=button?Dropdown:Combobox;
    return <Control aria-label="Choose" {...props}>
     {['Alpha','Beta','Gamma'].map(text=><Option key={text} text={text}>{text}</Option>)}
    </Control>
   }
   return <TagPicker {...props}>
    <TagPickerControl><Trigger aria-label="Choose"/></TagPickerControl>
    <TagPickerList><TagPickerOption value="a" text="Alpha">Alpha</TagPickerOption><TagPickerOption value="b" text="Beta">Beta</TagPickerOption><TagPickerOption value="c" text="Gamma">Gamma</TagPickerOption></TagPickerList>
   </TagPicker>
  }
  flushSync(()=>root.render(<FluentProvider key={id} theme={webLightTheme} style={{width:280}}><Picker/></FluentProvider>));
 };
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const file=path.join(dir,'chrome.json');
async function capture(){
 const browser=await chromium.launch({channel:'chrome'}),cases=[];
 try{
  const p=await browser.newPage({viewport:{width:320,height:240}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:source});
  for(const manual of [false,true])for(const button of [false,true])for(const mode of ['free','reject','accept','delay'])for(const initial of [false,true]){
   const c={id:cases.length,button,mode,initial,manual,steps:[]};
   await p.evaluate(c=>show(c),c);
   const trigger=p.locator(combo?'[role="combobox"]':button?'.fui-TagPickerButton':'.fui-TagPickerInput');
   await trigger.focus();
   const keys=mode==='delay'?
    ['start','close','ArrowDown','ArrowUp','ack','ArrowDown','ack','Escape','ArrowDown','ack','open','ArrowDown','close','open','close','ArrowDown','open','Escape','latest','ack','close']:
    ['start','ArrowDown','ArrowDown','Escape','Escape','ArrowUp','ArrowUp','Escape','Enter','Escape'];
   for(const key of keys){
    if(['open','close','ack','latest'].includes(key))await p.evaluate(key=>host(key),key);
    else
    if(key!=='start')await p.keyboard.press(key);
    await p.waitForTimeout(35);
    c.steps.push({key,expected:await trigger.evaluate(el=>[el.getAttribute('aria-expanded')==='true',window.log,document.getElementById(el.getAttribute('aria-activedescendant'))?.textContent||'',document.activeElement===el])});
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
 const probes=[false,true].map(button=>slint.loadSource(`
 ${combo?'import {REditableCombobox,RFluentDropdown} from "../base/combobox.slint";':'import {RTagPicker} from "../base/tag-picker.slint";'}
 export component Probe inherits Window {
  width:320px; height:240px;
  in property<bool> manual;
  in property<bool> button;
  in property<bool> controlled;
  in property<bool> accept-change;
  in property<bool> initial;
  out property<string> current: index < 0 ? "" : picker.${combo?'items':'options'}[index].text;
  out property<int> index: picker.${combo?'active-index':'active'};
  out property<bool> focused: picker.focused;
  public function host(v:bool) { picker.open = v; }
  out property<bool> expanded: picker.open;
  out property<string> log;
  out property<string> down: Key.DownArrow;
  out property<string> up: Key.UpArrow;
  out property<string> enter-key: Key.Return;
  out property<string> escape: Key.Escape;
  public function enter() { picker.${combo?"focus":"enter"}(); }
  picker := ${combo?(button?"RFluentDropdown":"REditableCombobox"):"RTagPicker"} {
   width:280px; ${combo?"":"button:root.button;"} disable-auto-focus:root.manual; controlled-open:root.controlled; default-open:root.initial;
   ${combo?"items":"options"}:[{value:"a",text:"Alpha"},{value:"b",text:"Beta"},{value:"c",text:"Gamma"}];
   open-change(v) => {
    root.log += v ? "+" : "-";
    if root.accept-change { self.open = v; }
   }
  }
 }`,path.resolve(__dirname,'tag-picker-controlled.slint'),{style:'fluent',quiet:true}).Probe);
 const errors=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const c of cases){
   const Probe=probes[Number(c.button)];
   const ui=new Probe({manual:c.manual,button:c.button,controlled:c.mode!=='free',accept_change:c.mode==='accept',initial:c.initial});
   ui.show();
   try{
    await wait(50);ui.enter();
    const pending=[];
    let seen=0;
    for(const step of c.steps){
     if(step.key==='latest'){assert.ok(pending.length);ui.host(pending.pop())}
     if(step.key==='ack'){assert.ok(pending.length);ui.host(pending.shift())}
     if(step.key==='open'||step.key==='close')ui.host(step.key==='open');
     const text={ArrowDown:ui.down,ArrowUp:ui.up,Escape:ui.escape,Enter:ui.enter_key}[step.key];
     if(text)for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
     await wait(35);
     while(seen<ui.log.length)pending.push(ui.log[seen++]==='+');
     step.actual=[ui.expanded,ui.log,ui.current,ui.focused];
     if(String(step.expected)!==String(step.actual))errors.push([c.id,step]);
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(path.join(dir,'result.json'),JSON.stringify(cases,null,2));
 console.log(cases.length,'cases',errors.length,'differences',JSON.stringify(errors.slice(0,3)));
 assert.equal(cases.length,32);assert.equal(cases.flatMap(c=>c.steps).length,408);
 assert.equal(errors.length,0);
}
run().catch(e=>{console.error(e);process.exitCode=1});
