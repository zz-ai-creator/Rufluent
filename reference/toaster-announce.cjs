const path=require('node:path'),assert=require('node:assert/strict');
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const steps=['info','duplicate','success','warning','error','quiet','urgent','focus','muted','blur','resume'];
async function react(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,Toaster,Toast,ToastTitle,ToastBody,ToastFooter,Link,useToastController} from '@fluentui/react-components';
 window.calls=[];
 function App(){
  const api=useToastController('live');
  React.useEffect(()=>{window.step=name=>{
   if(name==='focus')return document.querySelector('.fui-ToastTitle__action .fui-Link, .fui-Toast .fui-Link').focus();
   if(name==='blur')return document.querySelector('#outside').focus();
   const title=name==='duplicate'?'info':name;
   const intent=['warning','success','error'].includes(name)?name:name==='quiet'?'error':'info';
   const toast=<Toast><ToastTitle action={<Link>Close</Link>}>{title}</ToastTitle>
    <ToastBody subtitle="Now">Saved</ToastBody><ToastFooter><Link>Open</Link><Link>Undo</Link></ToastFooter></Toast>;
   const options={toastId:'one',intent,timeout:-1,politeness:name==='quiet'?'polite':name==='urgent'?'assertive':undefined};
   if(name==='info')api.dispatchToast(toast,options);
   else api.updateToast({...options,content:toast});
  }},[]);
  return <><button id="outside">Outside</button><Toaster toasterId="live" announce={(m,o)=>calls.push([m,o.politeness==='assertive'])}/></>
 }
 createRoot(document.querySelector('#root')).render(<FluentProvider theme={webLightTheme}><App/></FluentProvider>);
 `},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const snapshots=[];
 try{
  const p=await browser.newPage();await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});await p.waitForFunction(()=>window.step!==undefined);
  for(const name of steps){
   await p.evaluate(n=>step(n),name);await wait(100);
   snapshots.push(await p.evaluate(()=>calls));
  }
 }finally{await browser.close()}
 assert.equal(snapshots.at(-1).length,8);
 return snapshots;
}
async function run(){
 const expected=await react();
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const Probe=slint.loadSource(`
 import { RToaster,ToastData,ToastPoliteness } from "../base/toaster.slint";
 import { ToastIntent } from "../base/toast.slint";
 export component Probe inherits Window {
  width:600px;height:520px;
  callback spoken(string,bool);
  out property <string> message:t.live-message;
  out property <bool> urgent:t.live-assertive;
  in property <bool> external;
  private property <int> id;
  outside:=FocusScope {width:10px;height:10px;}
  private property <int> waiting-id;
  public function queue(){
   waiting-id=t.dispatch({heading:"Queued"});
   t.update(waiting-id,{heading:"Latest",intent:ToastIntent.warning},-1ms);
  }
  public function promote(){t.dismiss(id);}
  t:=RToaster {limit:1;animated:false;timeout:-1ms;external-announcer:root.external;
   announce(m,u)=>{root.spoken(m,u);}
  }
  public function step(name:string){
   if name=="focus" {t.focus-latest();return;}
   if name=="blur" {outside.focus();return;}
   let data={heading:name=="duplicate"?"info":name,trigger:"Close",message:"Saved",subtitle:"Now",primary:"Open",secondary:"Undo",
    intent:name=="warning"?ToastIntent.warning:name=="error"||name=="quiet"?ToastIntent.error:name=="success"?ToastIntent.success:ToastIntent.info,
    politeness:name=="quiet"?ToastPoliteness.polite:name=="urgent"?ToastPoliteness.assertive:ToastPoliteness.automatic};
   if name=="info" {id=t.dispatch(data);} else {t.update(id,data,-1ms);}
  }
 }`,path.join(__dirname,'toast-live.slint'),{style:'fluent',quiet:true}).Probe;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  const w=new Probe({external:true}),calls=[];
  w.spoken=(m,u)=>calls.push([m,u]);
  w.window.dispatchEvent({type:'window-active-changed',active:true});
  for(const [i,n] of steps.entries()){
   w.step(n);await wait(50);assert.deepEqual(calls,expected[i],n);assert.equal(w.message,'');
  }
  w.queue();await wait(100);
  assert.deepEqual(calls,expected.at(-1));
  w.promote();await wait(100);
  assert.deepEqual(calls,[...expected.at(-1),['Latest',true]]);
  w.hide();
  const q=new Probe();
  for(const n of ['info','duplicate','quiet','success','error'])q.step(n);
  for(const [name,urgent] of [['info',false],['success',true],['error',true],['quiet',false],['',false]]){
   assert.equal(q.message,name?name+'CloseSavedNowOpenUndo':'');assert.equal(q.urgent,urgent);
   if(name){
    const previous=q.message,start=Date.now();
    while(q.message===previous&&Date.now()-start<1200)await wait(10);
    assert(Date.now()-start>=440,'live message cleared too soon');
   }
  }
  q.hide();
  console.log(steps.length,'React announcement checkpoints and native priority queue passed');
 }finally{slint.quitEventLoop()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
