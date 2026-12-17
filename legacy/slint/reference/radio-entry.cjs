const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const keys={Tab:'Tab',Shift:'Shift',Space:'Space',ArrowRight:'RightArrow',ArrowUp:'UpArrow'};
const indexed=process.argv.includes('--indexed');
const gap=process.argv.includes("--gap");
const leave=process.argv.includes('--leave');
const late=leave||process.argv.includes('--late');
const none=process.argv.includes('--none');
const stars=process.argv.includes('--rating-hold');
const hold=process.argv.includes('--hold');
const burst=hold||late||none||process.argv.includes('--burst');
const update=process.argv.includes('--update');
const long=burst||update||process.argv.includes('--long');
const rows=Array.from({length:long?257:5},(_,i)=>({value:String(i+1),label:String(i+1),
 disabled:none||late?(none||![161,173,251].includes(i)):long?![21,97,173,251].includes(i):i===0||i===4||(gap&&i===2)}));
const reverse=process.argv.includes('--reverse');
function sequence(){
 if(stars)return ['Tab','Tab','Tab','hold','refocus','release','hold','hold','release',
   'hold','ArrowRight','release','Space','hold','ArrowUp','release','Space','hold','ArrowRight','ArrowUp','release',
   'hold','Tab','release','Shift+Tab','hold','Shift+Tab','release'];
 if(leave)return reverse?['Shift+Tab','ArrowUp','Shift+Tab']:['Tab','Tab','Tab','ArrowRight','Tab'];
 if(none)return reverse?['Shift+Tab']:['Tab','Tab','Tab'];
 if(hold)return ['Tab','Tab','Tab','hold','ArrowRight','release','Space','hold','ArrowUp','release','Space'];
 if(burst&&reverse)return ['Shift+Tab','Space','ArrowUp','ArrowUp','Space'];
 if(update)return ['Tab','Tab','Tab','update','ArrowRight','ArrowUp','ArrowUp','Space','refresh','ArrowRight'];
 if(long){
  const moves=['Tab','Tab','Tab','ArrowRight','ArrowRight','ArrowUp','ArrowUp','ArrowUp','Space'];
  return burst?moves:[...moves,'Tab','Shift+Tab'];
 }
 if(reverse)return ['Shift+Tab','Space','ArrowUp','Shift+Tab','Tab'];
 if(gap)return ['Tab','Tab','Tab','Space','Tab','Shift+Tab','ArrowUp','Tab'];
 return ['Tab','Tab','Tab','Tab','Shift+Tab','Space','ArrowRight','Tab','Shift+Tab','ArrowUp','Shift+Tab','Tab','Space'];
}
const steps=sequence();
const changed=rows.map((r,i)=>i===97||i===98?{...r,disabled:!r.disabled}:r);
const cases=[];
for(const rating of stars?[true]:long?[false]:[false,true])for(const rtl of [false,true])for(const controlled of [false,true])
 for(const initial of long?[0,174]:rating?[0,3]:[0,1,3])for(const half of stars?[true,false]:[true])cases.push({rating,rtl,controlled,initial,half});
async function capture(){
 const code=require('esbuild').buildSync({absWorkingDir:__dirname,stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,RadioGroup,Radio,Rating} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.loadCase=({rating,rtl,controlled,initial,half},id,items)=>{
  if(window.caseId!==id){window.log=[];window.caseId=id;}
  const v=rating?initial:String(initial||'');
  const props={onChange:(_,d)=>log.push(String(d.value)),[controlled?'value':'defaultValue']:v};
  root.render(<FluentProvider key={id} dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <button id="outer">Outer</button><button id="before">Before</button>
   {rating?<Rating {...props} step={half?0.5:1} max={4}/>:<RadioGroup {...props}>
    {items.map(item=><Radio key={item.value} {...item}/>)}
   </RadioGroup>}
   <button id="after">After</button></FluentProvider>);
 };`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   await p.evaluate(args=>loadCase(...args),[c,i,rows]);await p.waitForTimeout(60);
   if(long)await p.locator("input").nth(rows.length-1).waitFor({state:"attached"});
   if(process.argv.includes('--reverse'))await p.locator('#after').focus();
   c.results=[];
   for(const key of steps){
    if(key==='refresh')await p.evaluate(args=>loadCase(...args),[c,i,changed.map((r,j)=>j===58?{...r,disabled:false}:r)]);
    else if(key==='update')await p.evaluate(args=>loadCase(...args),[c,i,changed]);
    else if(key==='refocus')await p.evaluate(()=>{const el=document.activeElement;document.querySelector('#before').focus();el.focus()});
    else if(key==='hold')await p.keyboard.down('Space');
    else if(key==='release')await p.keyboard.up('Space');
    else await p.keyboard.press(key);
    await p.waitForTimeout(20);
    c.results.push(await p.evaluate(()=>[document.activeElement.value||document.activeElement.id,document.querySelector('input:checked')?.value||'',log.join('/')]));
   }
  }
 }finally{await browser.close()}
}
async function run(){
 await capture();
 if(process.argv.includes("--trace"))for(const c of cases)console.log(c.rating,c.rtl,c.controlled,c.initial,c.results.map(r=>r[0]).join(" "));
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui'),wait=n=>new Promise(r=>setTimeout(r,n));
 slint.runEventLoop({quitOnLastWindowClosed:false});
 const src=`
 import { RRadioGroup, RadioOption, RadioIndex } from "radio.slint";
 import { RRating } from "rating.slint";
 export component Probe inherits Window {
  width:300px;height:300px;
  in property<bool> rating;
  in property<bool> half;
  in property<bool> rtl;
  in property<bool> controlled;
  in property<int> initial;
  in property<[RadioOption]> items;
  out property<string> events;
  function report(v:string){ events += (events == "" ? "" : "/") + v; }
  ${Object.entries(keys).map(([k,v])=>'out property<string> k'+k+': Key.'+v+';').join(' ')}
  outer := FocusScope {}
  before := FocusScope {}
  in property<int> revision:-1;
  callback lookup(string,string)->RadioIndex;
  out property<bool> cached:radio.using-index;
  radio := RRadioGroup {
   model-revision: root.revision;
   navigation-index(v,f)=>{ return root.lookup(v,f); }
   enabled: !root.rating; rtl:root.rtl; controlled:root.controlled;
   default-value: root.initial == 0 ? "" : ""+root.initial;
   options: root.items;
   selected(v)=>{root.report(v);}
  }
  stars := RRating {
   enabled: root.rating; rtl:root.rtl; controlled:root.controlled;
   maximum:4;half:root.half;default-value:root.initial;
   selected(v)=>{root.report(""+v);}
  }
  after := FocusScope {}
  public function refocus(){before.focus();stars.focus();}
  public function from-end(){after.focus();}
  out property<string> current:outer.has-focus?"outer":before.has-focus?"before":after.has-focus?"after":radio.focused?""+(radio.index+1):stars.focused?""+(stars.focused-index+1)*(half?0.5:1):"";
  out property<bool> indexing:radio.indexing;
  out property<string> checked:rating?stars.form-value:radio.value;
 }`;
 const Probe=slint.loadSource(src,path.resolve(__dirname,'../base/entry.slint'),{style:'fluent',quiet:true}).Probe;
 let errors=0;
 for(const c of cases){
  const ui=new Probe();
  for(const k of ['rating','rtl','controlled','initial','half'])ui[k]=c[k];
  const model=new slint.ArrayModel(rows.slice());ui.items=model;
  const rebuild=()=>{
   if(!indexed)return;
   ui.lookup=require('../host/radio-index.cjs').radioIndex(Array.from(model),slint);
   ui.revision++;
  };
  rebuild();
  if(burst){
   for(let n=0;n<150&&!ui.indexing;n++)await wait(1);
   assert(ui.indexing,"expected an unfinished scan");
  }else await wait(long?220:40);
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  if(process.argv.includes('--reverse')){ui.from_end();if(!burst)await wait(10);}
  let first=true;
  for(const [i,key] of steps.entries()){
   if(key==='update'){
    model.setRowData(97,changed[97]);
    model.setRowData(98,changed[98]);
    rebuild();await wait(180);
   }
   if(key==='refresh'){
    model.setRowData(58,{...changed[58],disabled:false});
    rebuild();await wait(180);
   }
   if(leave&&i===steps.length-1)assert(ui.indexing,"input must precede the completed scan");
   if(key==='hold'||key==='release')ui.window.dispatchEvent({type:key==='hold'?'key-pressed':'key-released',text:ui.kSpace});
   if(key==='refocus')ui.refocus();
   const seq=key==='refocus'||key==='hold'||key==='release'||key==='update'||key==='refresh'?[]:key.split('+').map(k=>ui['k'+k]);
   for(const text of seq)ui.window.dispatchEvent({type:'key-pressed',text});
   for(const text of seq.reverse())ui.window.dispatchEvent({type:'key-released',text});
   if(burst){
    if(i<steps.length-1)continue;
    if(!leave)assert(ui.indexing,"burst must finish before the scan");
    await wait(300);
    assert(!ui.indexing);
   }else if(!long)await wait(10);
   if(indexed)assert(ui.cached);
   const got=[ui.current,ui.checked,ui.events];
   if(JSON.stringify(got)!==JSON.stringify(c.results[i])){
    if(first)console.log(c.rating,c.rtl,c.controlled,c.initial,i,key,got,c.results[i]);
    first=false;errors++;
   }
  }
 }
 assert.equal(errors,0);
 console.log(cases.length*(burst?1:steps.length),burst?'queued radio traces matched':'radio and rating entry states matched');
}
run().then(()=>process.exit(0),e=>{console.error(e);process.exit(1)});
