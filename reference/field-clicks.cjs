const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const compile=require('../tools/provider.cjs');
const dir=path.resolve(__dirname,'../.local/field-clicks');
fs.mkdirSync(dir,{recursive:true});
const wrapped=process.argv.includes('--wrapped');
const names=['Input','Textarea','Select','SpinButton','Slider','Combobox','Dropdown','Checkbox','Switch','SearchBox','TagPickerInput','TagPickerButton'];
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Field,Input,Textarea,Select,SpinButton,Slider,Combobox,Dropdown,Checkbox,Switch,SearchBox,TagPicker,TagPickerControl,TagPickerInput,TagPickerButton,TagPickerList} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=({id,kind,disabled,rtl,controlled})=>{
  const Control=[Input,Textarea,Select,SpinButton,Slider,Combobox,Dropdown,Checkbox,Switch,SearchBox,TagPickerInput,TagPickerButton][kind];
  window.changes=0;
  flushSync(()=>root.render(
   <FluentProvider key={id} theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
    <Field label="Name" required style={{position:'absolute',left:10,top:10,width:300}}>
     {kind>=10?<TagPicker disabled={disabled}><TagPickerControl><Control/></TagPickerControl><TagPickerList/></TagPicker>:
     <Control disabled={disabled} {...(controlled?{checked:false}:{})} onChange={()=>window.changes++}/>}
    </Field>
   </FluentProvider>));
 };
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function capture(){
 const browser=await chromium.launch({channel:'chrome'}),cases=[];
 try{
  const p=await browser.newPage({viewport:{width:320,height:320}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const [kind,name] of names.entries())for(const rtl of [false,true])for(const disabled of [false,true])
  for(const controlled of [7,8].includes(kind)?[false,true]:[false]){
   const c={id:cases.length,kind,name,rtl,disabled,controlled,steps:[]};
   await p.evaluate(o=>show(o),c);
   for(const marker of [false,true,"top","bottom"]){
    const pos=await p.evaluate(marker=>{
     const label=document.querySelector('.fui-Field__label'),range=document.createRange();
     if(typeof marker==='string'){
      const b=label.getBoundingClientRect();
      return {x:b.x+b.width/2,y:marker==='top'?b.top:b.bottom-1};
     }
     range.selectNodeContents(marker?label.querySelector('.fui-Label__required'):label.firstChild);
     const b=range.getBoundingClientRect();return {x:b.x+b.width/2,y:b.y+b.height/2};
    },marker);
    await p.mouse.click(pos.x,pos.y);
    await p.waitForTimeout(40);
    const expected=await p.evaluate(kind=>{
     const control=document.querySelector('.fui-Field__label').control;
     if(kind===11){
      if(control)throw Error('Button unexpectedly associated');
      const button=document.querySelector('.fui-TagPickerButton');
      return [button===document.activeElement,false,button.getAttribute('aria-expanded')==='true',window.changes];
     }
     if(!control)throw Error('Missing associated control');
     return [control===document.activeElement,!!control.checked,control.getAttribute('aria-expanded')==='true',window.changes];
    },kind);
    c.steps.push({marker,pos,expected});
   }
   cases.push(c);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'chrome.json'),JSON.stringify(cases,null,2));
 return cases;
}
function verifyBindings(){
 const bind=body=>compile('RField { '+body+' }');
 assert.match(bind('RInput {}'),/label-clicked => .*vm-control-\d+\.focus/);
 assert.match(bind('box := RCheckBox {}'),/label-clicked => \{ box\.activate-label\(\);/);
 assert.match(bind('Rectangle { VerticalLayout { RInput {} } }'),/label-clicked => .*vm-control-\d+\.focus/);
 for(const body of ['RInput {} RSelect {}','if ready: RInput {}','for row in rows: RInput {}',
                   'if ready: Rectangle { RInput {} }','Rectangle { RInput {} } RSelect {}','RRadioGroup {}','RSwatchPicker {}'])
  assert.doesNotMatch(bind(body),/label-clicked =>/);
 const wrappedField=contents=>compile('component Box inherits Rectangle { '+contents+' } RField { box := Box {} }');
 assert.doesNotMatch(wrappedField('RInput {} RSelect {}'),/label-clicked =>/);
 assert.doesNotMatch(wrappedField('if ready: RInput {}'),/label-clicked =>/);
 assert.match(wrappedField('public function vm_activate_label() {} RInput {}'),/box\.vm-activate-label-\d+\(/);
 const manual=bind('label-clicked => { root.pick(); } RInput {}');
 assert.equal(manual.match(/label-clicked/g).length,1);
 assert.match(manual,/root\.pick\(\)/);
 compile.build(path.resolve(__dirname,'../gallery/only-field-clicks.slint.in'),{check:true});
}
async function run(){
 verifyBindings();
 const cases=process.argv.includes('--native')?JSON.parse(fs.readFileSync(path.join(dir,'chrome.json'),'utf8')):await capture();
 process.env.SLINT_BACKEND='winit-skia-software';process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const controls=['RInput','RTextArea','RSelect','RSpinButton','RSlider','REditableCombobox','RFluentDropdown','RCheckBox','RSwitch','RSearchBox','RTagPicker','RTagPicker'];
 const modules=['field','inputs','select','spin','slider','combobox','combobox','checkbox','switch','search','tag-picker','tag-picker'];
 const failures=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const [kind,type] of controls.entries()){
   const toggle=kind===7||kind===8;
   const props=`     in property <bool> disabled;
     in property <bool> controlled;
`;
   const outputs=`     out property <bool> focused: child.focused;
     out property <bool> checked: ${toggle?'child.checked':'false'};
     out property <bool> expanded: ${kind===2?'child.expanded':[5,6,10,11].includes(kind)?'child.open':'false'};
     out property <int> changes;
`;
   const child=`      child := ${type} {
       ${kind>=10?'disabled: root.disabled; button: '+(kind===11)+';':'enabled: !root.disabled;'} rtl:root.rtl;
       ${toggle?'controlled: root.controlled; change(v) => { root.changes += 1; }':''}
      }`;
   const pass='child := Middle { disabled:root.disabled; controlled:root.controlled; }';
   const forwarded=['focused','checked','expanded','changes'].map(k=>
    'out property <'+(k==='changes'?'int':'bool')+'> '+k+': child.'+k+';').join(' ');
   const file=path.join(dir,type+'.slint');
   if(wrapped){
    fs.writeFileSync(path.join(dir,'leaf-'+type+'.slint.in'),`
     import {${type}} from "../../base/${modules[kind]}.slint";
     export component Leaf inherits Rectangle { ${props} ${outputs} Rectangle { ${child} } }`);
    fs.writeFileSync(path.join(dir,'middle-'+type+'.slint.in'),`
     import { Leaf as Inner } from "leaf-${type}.slint";
     export component Middle inherits Rectangle { ${props} ${forwarded}
      VerticalLayout { ${pass.replace('Middle','Inner')} }
     }`);
   }
   const template=`
    import {RField} from "../../base/field.slint";
    ${wrapped?`import {Middle} from "middle-${type}.slint";`:`import {${type}} from "../../base/${modules[kind]}.slint";`}
    export component Probe inherits Window {
     width:320px; height:320px;
     in property <bool> rtl;
     ${props} ${wrapped?forwarded:outputs}
     RField {
      x:10px; y:10px; width:300px; height:self.preferred-height;
      rtl:root.rtl; label:"Name"; required:true;
      ${wrapped?'Rectangle { '+pass+' }':child}
     }
    }`;
   fs.writeFileSync(file+'.in',template);
   compile.build(file+'.in');
   const src=fs.readFileSync(file,'utf8');
   assert.match(src,/label-clicked =>/);
   if(wrapped)assert.match(src,/child\.vm-activate-label/);
   const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).Probe;
   for(const c of cases.filter(c=>c.kind===kind)){
    const ui=new Probe({rtl:c.rtl,disabled:c.disabled,controlled:c.controlled});
    ui.show();await wait(60);
    try{
     for(const step of c.steps){
      for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
       ui.window.dispatchEvent({type,position:step.pos,button:'left'});
      await wait(40);
      step.actual=[ui.focused,ui.checked,ui.expanded,ui.changes];
      if(String(step.actual)!==String(step.expected))failures.push([c.id,c.name,c.rtl,c.disabled,step.marker,step.expected,step.actual]);
     }
    }finally{ui.hide()}
   }
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(path.join(dir,wrapped?'wrapped.json':'result.json'),JSON.stringify(cases,null,2));
 console.log(cases.length,'cases',failures.length,'differences',failures.slice(0,4));
 assert.equal(cases.length,56);assert.ok(cases.every(c=>c.steps.every(s=>s.actual)));assert.equal(cases.flatMap(c=>c.steps).length,224);
 assert.equal(failures.length,0);
}
const filename=path.join(dir,wrapped?'wrapped.log':'direct.log');
if(process.platform==='win32'&&!process.argv.includes('--private-desktop')){
 fs.writeFileSync(filename,'');
 try{
  require('node:child_process').execFileSync('python',['-I','-c',
   'import sys;sys.path.insert(0,sys.argv[1]);from hidden_viewer import run_hidden;run_hidden(*sys.argv[2:],timeout=140)',
   __dirname,process.execPath,__filename,'--private-desktop',...process.argv.slice(2)],{windowsHide:true});
 }finally{process.stdout.write(fs.readFileSync(filename,'utf8'))}
}else{
 run().then(()=>fs.writeFileSync(filename,'56 cases, 224 label clicks passed\n')).catch(e=>{
  fs.writeFileSync(filename,String(e.stack));console.error(e);process.exitCode=1;
 });
}
