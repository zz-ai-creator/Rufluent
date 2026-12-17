const {chromium}=require('playwright-core');
const path=require('node:path'),assert=require('node:assert/strict');
const checkbox=process.argv.includes('--checkbox');
const kind=checkbox?'checkbox':'switch',component=checkbox?'RCheckBox':'RSwitch';
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,${checkbox?'Checkbox':'Switch'} as Control} from '@fluentui/react-components';
 const root=createRoot(document.querySelector('#root'));
 window.load=(c,id)=>{
  window.events=[];
  flushSync(()=>root.render(<FluentProvider theme={webLightTheme}><form key={id}>
   <button type="button" id="start">Start</button>
   <Control name="s" required label="Preview" disabled={!c.enabled} {...(c.focusable?{disabledFocusable:true}:{})}
    {...(c.controlled?{checked:c.initial}:{defaultChecked:c.initial})}
    onChange={(_,v)=>events.push(v.checked)}/>
   <button type="button">End</button>
  </form></FluentProvider>));
  if(c.initial==='mixed')window.mixedIcon=document.querySelector('.fui-Checkbox__indicator svg').innerHTML;
  document.querySelector('#start').focus();
 };
 window.read=()=>{
  const input=document.querySelector('input');
  return [input===document.activeElement,input.checked,input.willValidate&&input.validity.valueMissing,
   new FormData(input.form).has('s'),events.slice(),
   input.indeterminate,!!window.mixedIcon&&document.querySelector('.fui-Checkbox__indicator svg')?.innerHTML===window.mixedIcon];
 };`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const actions=['reset','Tab','hold','hold','release','hold','refocus','release','Space','Enter','input','label','input','Space','Tab','label','Space','input','reset','label','reset','Space','Space','reset','reset','input','input'];
async function react(){
 const browser=await chromium.launch({channel:'chrome'});
 const cases=[];
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const enabled of [true,false])for(const focusable of checkbox?[false]:[true,false])
  for(const controlled of [false,true])for(const initial of checkbox?[false,true,'mixed']:[false,true]){
   const c={enabled,focusable,controlled,initial};
   await page.evaluate(args=>load(...args),[c,cases.length]);
   const steps=[];
   for(const action of actions){
    if(['input','label'].includes(action)){
     const box=await page.locator(action).boundingBox();
     await page.mouse.click(box.x+box.width/2,box.y+box.height/2);
    }else if(action==='reset')await page.evaluate(()=>document.querySelector('form').reset());
    else if(action==='hold')await page.keyboard.down('Space');
    else if(action==='release')await page.keyboard.up('Space');
    else if(action==='refocus')await page.evaluate(()=>{
      document.querySelector('#start').focus();
      document.querySelector('input').focus();
    });
    else await page.keyboard.press(action);
    steps.push(await page.evaluate(()=>read()));
   }
   cases.push({c,steps});
  }
 }finally{await browser.close()}
 return cases;
}
async function verify(cases){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const Probe=slint.loadSource(`
  import {${component}} from "../base/${kind}.slint";
  export component Probe inherits Window {
    width:200px; height:90px;
    in property <bool> available;
    in property <bool> focusable;
    in property <bool> controlled;
    in property <bool> initial;
    out property <bool> current:item.checked;
    out property <bool> missing:item.value-missing;
    out property <bool> submitted:item.submits-value;
    out property <bool> focused:item.focused;
    out property <string> tab:Key.Tab;
    out property <string> enter:Key.Return;
    callback requested(bool);
    out property <int> toggles;
    start := FocusScope {y:0px;height:20px;}
    in property <bool> partial;
    out property <bool> indeterminate:${checkbox?'item.indeterminate':'false'};
    out property <bool> mixed:${checkbox?'item.mixed':'false'};
    item := ${component} {
      x:0px; y:24px; width:140px; text:"Preview"; name:"s"; required:true;
      controlled:root.controlled; default-checked:root.initial;
      enabled:root.available; ${checkbox?'default-mixed:root.partial;':'disabled-focusable:root.focusable;'}
      change(v)=>{root.requested(v);}
      toggled=>{root.toggles+=1;}
    }
    FocusScope {y:66px;height:20px;}
    public function reset(){item.reset-form();}
    public function begin(){start.focus();}
    public function refocus(){start.focus();item.focus();}
  }`,path.join(__dirname,'probe.slint'),{style:'fluent',quiet:true}).Probe;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 for(const {c,steps} of cases){
  const events=[];
  const ui=new Probe({available:c.enabled,focusable:c.focusable,controlled:c.controlled,initial:c.initial===true,partial:c.initial==='mixed'});
  ui.requested=v=>events.push(v);
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});ui.begin();
  await wait(40);
  let i=0;
  for(const action of actions){
   if(['input','label'].includes(action)){
    const position={x:action==='input'?20:75,y:40};
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position,button:'left'});
   }else if(action==='hold'||action==='release'){
    send({type:action==='hold'?'key-pressed':'key-released',text:' '});
   }else if(action==='reset')ui.reset();
   else if(action==='refocus')ui.refocus();
   else {
    const text={Tab:ui.tab,Enter:ui.enter,Space:' '}[action];
    for(const type of ['key-pressed','key-released'])send({type,text});
   }
   await wait(18);
   const actual=[ui.focused,ui.current,ui.missing,ui.submitted,events,ui.indeterminate,ui.mixed];
   assert.equal(ui.toggles,c.focusable?0:steps[i][4].length,JSON.stringify({c,i,actual,expected:steps[i]}));
   assert.deepEqual(actual,steps[i],JSON.stringify({c,i,actual,expected:steps[i]}));
   i++;
  }
 }
 console.log(cases.length*actions.length,kind,'focus, change, checked and form states matched');
}
react().then(verify).then(()=>process.exit(0),e=>{console.error(e);process.exit(1)});
