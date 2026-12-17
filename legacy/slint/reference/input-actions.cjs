const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/input-actions');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Input,Button} from '@fluentui/react-components';
 import {Search16Regular,Search20Regular,Dismiss16Regular} from '@fluentui/react-icons';
 const root=createRoot(document.getElementById('root'));
 function Example({rtl,disabled,readOnly,buttonDisabled,leading,leadingDisabled}){
   const [value,setValue]=React.useState('');
   return (<FluentProvider theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
    {leading&&<Button id="previous" style={{position:'absolute',left:20,top:60}}>Previous</Button>}
    <Input value={value} onChange={(_,data)=>setValue(data.value)} style={{position:'absolute',left:20,top:20,width:280}} disabled={disabled} readOnly={readOnly}
     contentBefore={leading?<Button id="search" size="small" appearance="subtle" aria-label="Search"
       disabled={leadingDisabled} icon={<Search16Regular/>} onClick={()=>window.searches++}/>:<Search20Regular/>} contentAfter={<Button size="small" appearance="subtle" aria-label="Clear"
      disabled={buttonDisabled} icon={<Dismiss16Regular/>} onClick={()=>{window.count++;setValue('')}}/>}/>
    <Button id="next" style={{position:"absolute",left:204,top:60}}>Next</Button>
   </FluentProvider>);
 }
 window.show=props=>{
   window.count=0;window.searches=0;
   flushSync(()=>root.render(<Example key={props.id} {...props}/>));
 };
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function capture(){
 const browser=await chromium.launch({channel:'chrome'}),cases=[];
 try{
  const page=await browser.newPage({viewport:{width:320,height:100}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const leading of [false,true])for(const rtl of [false,true])for(const state of [
    {},{disabled:true},{readOnly:true},{buttonDisabled:true},
    ...(leading?[{leadingDisabled:true},{leadingDisabled:true,buttonDisabled:true},{disabled:true,buttonDisabled:true,leadingDisabled:true}]:[])
  ]){
   const c={id:cases.length,leading,rtl,...state,steps:[]};
   await page.evaluate(o=>show(o),c);
   const stops=1+Number(!state.leadingDisabled)+Number(!state.disabled)+Number(!state.buttonDisabled);
   const keys=leading?['previous',...Array(stops).fill('Tab'),...Array(stops).fill('Shift+Tab'),'search','Enter','Space','input','x','button']:
    ['input','a','icon','input','b','button','Enter','Space','icon','input','c','Tab','Enter'];
   for(const key of keys){
    const step={key};
    if(['input','icon','button','previous','search'].includes(key)){
     const b=await page.locator(['previous','search'].includes(key)?'#'+key:key==='icon'?'.fui-Input__contentBefore':key==='button'?'.fui-Input__contentAfter button':'.fui-Input input').boundingBox();
     step.position={x:b.x+b.width/2,y:b.y+b.height/2};
     await page.mouse.click(step.position.x,step.position.y);
    }else await page.keyboard.press(key);
    step.expected=await page.evaluate(()=>[document.querySelector('input').value,
      ['next','search','previous'].includes(document.activeElement.id)?document.activeElement.id:document.activeElement.matches('input,button')?document.activeElement.localName:'',
      document.querySelector('.fui-Input').matches(':focus-within'),window.count,window.searches]);
    c.steps.push(step);
   }
   cases.push(c);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'chrome.json'),JSON.stringify(cases,null,2));
 return cases;
}
async function run(){
 const cases=await capture();
 process.env.SLINT_BACKEND='winit-skia-software';process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-input-actions.slint');
 const Demo=slint.loadSource(fs.readFileSync(file,'utf8').replace('inherits Window {','inherits Window { out property <string> shift: Key.Shift;'),file,{style:'fluent',quiet:true}).InputActionsDemo;
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),fail=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const c of cases){
   const ui=new Demo({rtl:c.rtl,leading:c.leading,leading_disabled:!!c.leadingDisabled,disabled:!!c.disabled,read_only:!!c.readOnly,button_disabled:!!c.buttonDisabled});
   ui.show();await wait(60);
   try{
    for(const step of c.steps){
     const {key,position}=step;
     if(position)for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
       ui.window.dispatchEvent({type,position,button:'left'});
     else if(key==='Shift+Tab'){
       for(const text of [ui.shift,'\t'])ui.window.dispatchEvent({type:'key-pressed',text});
       for(const text of ['\t',ui.shift])ui.window.dispatchEvent({type:'key-released',text});
     }else for(const type of ['key-pressed','key-released'])
       ui.window.dispatchEvent({type,text:({Enter:'\n',Tab:'\t',Space:' '})[key]||key});
     await wait(15);
     step.actual=[ui.current,ui.target,ui.within,ui.count,ui.searches];
     if(JSON.stringify(step.expected)!==JSON.stringify(step.actual))fail.push({id:c.id,...step});
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(path.join(dir,'result.json'),JSON.stringify(cases,null,2));
 assert.equal(cases.length,22);
 assert.equal(cases.flatMap(c=>c.steps).length,282);
 for(const c of cases)if(!c.leading)assert.equal(c.steps.length,13);
 console.log(cases.flatMap(c=>c.steps).length,'steps',fail.length,'differences',fail.slice(0,3));
 assert.equal(fail.length,0);
}
run().catch(e=>{console.error(e);process.exitCode=1});
