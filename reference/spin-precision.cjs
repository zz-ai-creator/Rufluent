const assert=require('node:assert/strict'),path=require('node:path');
const {chromium}=require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const cases=[
 {defaultValue:125,precision:-1,step:10},
 {defaultValue:-125,precision:-1,step:10},
 {defaultValue:250,precision:-2,step:100},
 {defaultValue:20,precision:-1,step:1},
 {defaultValue:1.23456,step:0.0001},
 {defaultValue:0.123456,step:0.00001},
 {defaultValue:1.2,step:0.1,max:1.3},
 {defaultValue:2,step:0.25,precision:0}
];
const edits=[
 {value:5,displayValue:'5 px',typed:'5'},
 {value:5,displayValue:'5 px',typed:'5 px'},
 {value:null,typed:''},
 {value:null,typed:'null'},
 {value:null,typed:'25',blur:true},
 {value:null,displayValue:'None',typed:'None'},
 {defaultValue:1.25,precision:1,typed:'1.3'},
 {defaultValue:1.25,precision:1,typed:'1.25'},
 {defaultValue:3,typed:'47',cancel:true},
 {value:3,displayValue:'3px',typed:'3',blur:true},
 {defaultValue:3,typed:'12',blur:true},
 {value:5,displayValue:'5 px',typed:'6',advance:true}
];
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {SpinButton} from '@fluentui/react-components';
 window.events=[];
 createRoot(document.body.appendChild(document.createElement('div'))).render(<SpinButton {...window.props}
   onChange={(_,d)=>events.push(d.value??d.displayValue)}/>);
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const Probe=slint.loadSource(`
 import {RSpinButton} from "../base/spin.slint";
 export component Probe inherits Window {
    width: 180px; height: 72px;
    out property <bool> editingFocus: spin.focused;
    in property <float> initial;
    in property <float> delta;
    in property <int> digits: -1000;
    in property <float> upper: 1000;
    out property <string> shown: spin.text;
    out property <string> up: Key.UpArrow;
    out property <string> down: Key.DownArrow;
    out property <string> tab: Key.Tab;
    in property <bool> controlled;
    in property <bool> empty;
    in property <string> display;
    out property <string> enter: Key.Return;
    out property <string> escape: Key.Escape;
    out property <string> back: Key.Backspace;
    public function select() { spin.select-all(); }
    callback submitted(string);
    callback change(float);
    spin := RSpinButton { y: 0px; default-value: root.initial; step: root.delta; precision: root.digits;
        controlled: root.controlled; default-empty: root.empty; display-value: root.display;
        display-requested(s) => { root.submitted(s); }
        maximum: root.upper; value-requested(v) => { root.change(v); } }
    TextInput { y: 40px; }
 }`,path.join(__dirname,'spin-precision.slint'),{style:'fluent'}).Probe;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  for(const test of [...cases,...edits]){
   const {typed,cancel,blur,advance,...props}=test;
   const p=await browser.newPage();
   await p.evaluate(o=>window.props=o,props);
   await p.addScriptTag({content:code});
   await p.locator('input').waitFor();
   const events=[];
   const ui=new Probe({initial:props.defaultValue??props.value??0,delta:props.step??1,
     controlled:'value' in props,empty:props.value===null,display:props.displayValue??'',submitted:s=>events.push(s),digits:props.precision??-1000,
     upper:props.max??1000,change:v=>events.push(v)});
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   const sequence=[['Tab',ui.tab]];
   if(typed===undefined)sequence.push(['ArrowUp',ui.up],['ArrowUp',ui.up],['ArrowDown',ui.down]);
   else {
    if(advance)sequence.push(['ArrowUp',ui.up]);
    sequence.push(['Control+a'],['Backspace',ui.back],...[...typed].map(c=>[c===' '?'Space':c,c]),
      cancel?['Escape',ui.escape]:blur?['Tab',ui.tab]:['Enter',ui.enter]);
   }
   for(const [key,text] of sequence){
    await p.keyboard.press(key);
    if(key==='Control+a')ui.select();
    else for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
    await new Promise(resolve=>setTimeout(resolve,25));
    const expected=await p.evaluate(()=>[document.querySelector('input').value,events,document.activeElement===document.querySelector('input')]);
    assert.equal(ui.editingFocus,expected[2],JSON.stringify({test,key}));
    const normalized=v=>typeof v==="number"?Math.fround(v):v;
    assert.deepEqual([ui.shown,events.map(normalized)],[expected[0],expected[1].map(normalized)],JSON.stringify({test,key}));
   }
   await p.close();
  }
  console.log(cases.length,'precision cases and',edits.length,'edit cases passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
