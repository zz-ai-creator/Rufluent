const assert=require('node:assert/strict'), path=require('node:path');
const {chromium}=require('playwright-core');
const cases=[
 ['RadioGroup','radio','RRadioGroup','selected','controlled:true; options:[{label:"A",value:"a"},{label:"B",value:"b"}];'],
 ['ToolbarButton','toolbar','RToolbarButton','invoke','item:{text:"Save"};'],
 ['Toolbar','toolbar','RToolbar','command','items:[{text:"A",value:"a"},{text:"B",value:"b"}];'],
 ['Button','fluent-buttons','RFluentButton','activate',''],
 ['BreadcrumbButton','breadcrumb','RBreadcrumbButton','activate',''],
 ['AccordionHeader','accordion','RAccordionHeader','toggle',''],
 ['Radio','radio','RRadio','selected',''],
 ['Selectable','card','RCard','selection-change','selectable:true;'],
 ['Card','card','RCard','activate','interactive:true;']
];
const source=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Button,BreadcrumbButton,AccordionHeader,AccordionItem,Accordion,Radio,Card,RadioGroup,Toolbar,ToolbarButton} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.mount=name=>{
  window.total=0;
  const fire=()=>window.total++;
  const controls={
   RadioGroup:<RadioGroup value="" onChange={fire}><Radio label="A" value="a"/><Radio label="B" value="b"/></RadioGroup>,
   ToolbarButton:<Toolbar><ToolbarButton onClick={fire}>Save</ToolbarButton></Toolbar>,
   Toolbar:<Toolbar><ToolbarButton onClick={fire}>A</ToolbarButton><ToolbarButton onClick={fire}>B</ToolbarButton></Toolbar>,
   Button:<Button onClick={fire}>Save</Button>,
   BreadcrumbButton:<BreadcrumbButton onClick={fire}>Files</BreadcrumbButton>,
   AccordionHeader:<Accordion collapsible onToggle={fire}><AccordionItem value="a"><AccordionHeader>Files</AccordionHeader></AccordionItem></Accordion>,
   Selectable:<Card onSelectionChange={fire}>File</Card>,
   Card:<Card onClick={fire}>File</Card>,
   Radio:<Radio label="File" onChange={fire}/>
  };
  flushSync(()=>root.render(<FluentProvider theme={webLightTheme}>{controls[name]}</FluentProvider>));
  window.target=document.querySelector(name==='Selectable'?'#root input':'#root button,#root input,#root [role=button],#root .fui-Card');
  if(!target)throw Error(name+document.getElementById("root").innerHTML.slice(0,250));
  target.focus();
 };
`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const steps=['down','refocus','up','down','down','up'];
const grouped=name=>['Toolbar','RadioGroup'].includes(name);
const sequence=name=>grouped(name)?[...steps,'down','ArrowRight','up','down','ArrowLeft','up']:steps;
async function run(){
 const browser=await chromium.launch({channel:'chrome'});
 const samples=[];
 try{
  const page=await browser.newPage();
  await page.setContent('<button id="start">Start</button><div id="root"></div>');
  await page.addScriptTag({content:source});
  for(const [name] of cases){
   await page.evaluate(n=>mount(n),name);
   if(grouped(name))await page.waitForTimeout(120);
   const counts=[];
   for(const step of sequence(name)){
    if(step==='refocus')await page.evaluate(()=>{document.querySelector('#start').focus();target.focus()});
    else if(step.startsWith('Arrow'))await page.keyboard.press(step);
    else await page.keyboard[step]('Space');
    if(grouped(name))await page.waitForTimeout(20);
    counts.push(grouped(name)?await page.evaluate(()=>[window.total,Array.from(document.querySelectorAll('#root input,#root button')).indexOf(document.activeElement)]):await page.evaluate(()=>document.activeElement===target?window.total:-1));
   }
   if(name==='Card'){
    await page.keyboard.press('Enter');
    counts.push(await page.evaluate(()=>window.total));
    await page.locator('.fui-Card').click();
    counts.push(await page.evaluate(()=>window.total));
   }
   samples.push(counts);
  }
 }finally{await browser.close()}
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 slint.runEventLoop({quitOnLastWindowClosed:false});
 for(const [i,[name,file,component,event,props]] of cases.entries()){
  const {Probe}=slint.loadSource(`
   import {${component}} from "../base/${file}.slint";
   export component Probe inherits Window {
    width:240px;height:120px;
    out property <int> total;
    out property <string> enter: Key.Return;
    out property <string> left: Key.LeftArrow;
    out property <string> right: Key.RightArrow;
    out property <int> position: ${grouped(name)?'target.focused ? target.index : -1':'0'};
    start:=FocusScope {height:20px;}
    target:=${component} {y:30px; width:180px; height:60px; ${props} ${event}=>{root.total+=1;}}
    public function refocus(){start.focus();target.focus();}
   }`,path.join(__dirname,'space-focus.slint'),{style:'fluent',quiet:true});
  const ui=new Probe();
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  ui.refocus();
  const counts=[];
  for(const step of sequence(name)){
   if(step==='refocus')ui.refocus();
   else if(step.startsWith('Arrow')){
    for(const type of ['key-pressed','key-released'])send({type,text:step==='ArrowLeft'?ui.left:ui.right});
   }
   else send({type:step==='down'?'key-pressed':'key-released',text:' '});
   await new Promise(r=>setTimeout(r,20));
   counts.push(grouped(name)?[ui.total,ui.position]:ui.total);
  }
  if(name==='Card'){
   for(const type of ['key-pressed','key-released'])send({type,text:ui.enter});
   counts.push(ui.total);
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:40,y:50},button:'left'});
   counts.push(ui.total);
  }
  assert.deepEqual(counts,samples[i],name);
  console.log(name,counts.length,"focus and activation checks passed");
 }
}
run().then(()=>process.exit(0),e=>{console.error(e);process.exit(1)});
