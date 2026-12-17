const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const compile=require('../tools/provider.cjs');
const kinds=['Input','Textarea','Select','SpinButton','Slider','Combobox','Dropdown','Checkbox','Switch','RadioGroup','SwatchPicker','TagPickerInput','SearchBox'];
const types=['RInput','RTextArea','RSelect','RSpinButton','RSlider','REditableCombobox','RFluentDropdown','RCheckBox','RSwitch','RRadioGroup','RSwatchPicker','RTagPickerInput','RSearchBox'];
const dir=path.resolve(__dirname,'../.local/field-associations');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Field,Input,Textarea,Select,SpinButton,Slider,Combobox,Dropdown,Checkbox,Switch,RadioGroup,SwatchPicker,TagPicker,TagPickerControl,TagPickerInput,TagPickerList,SearchBox} from '@fluentui/react-components';
 window.updateField=({state,message,hint,role,required})=>flushSync(()=>root.render(
  <FluentProvider theme={webLightTheme}>
   <Field label="Name" required={required} hint={hint} validationState={state}
    validationMessage={role?{role,children:message}:message}><Input/></Field>
  </FluentProvider>));
 function Picker(props){return <TagPicker><TagPickerControl><TagPickerInput {...props}/></TagPickerControl><TagPickerList/></TagPicker>}
 const root=createRoot(document.getElementById('root'));
 window.show=({size,required,state,extra,override})=>flushSync(()=>root.render(
  <FluentProvider theme={webLightTheme}>
   <span id="extra">Local</span>
   {[Input,Textarea,Select,SpinButton,Slider,Combobox,Dropdown,Checkbox,Switch,RadioGroup,SwatchPicker,Picker,SearchBox].map((Control,i)=>
    <Field key={i} label={'Item '+i} size={size} required={required} hint="Hint"
      validationState={state} validationMessage={state==='none'?undefined:'Check'}>
     <Control aria-describedby={extra?'extra':undefined}
      {...(override?{'aria-invalid':false,...([4,6,9,10].includes(i)?{'aria-required':false}:{required:false})}:{})}/>
    </Field>)}
  </FluentProvider>));
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function main(){
 const browser=await chromium.launch({channel:'chrome'}),cases=[],updates=[];
 try{
  const page=await browser.newPage();
  await page.setContent('<body><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const override of [false,true])for(const extra of [false,true])for(const size of ['small','medium','large'])
   for(const required of [false,true])for(const state of ['none','error','warning','success']){
    const c={size,required,state,extra,override};
    c.dom=await page.evaluate(o=>{
     show(o);
     return Array.from(document.querySelectorAll('.fui-Field'),(el,i)=>{
      const label=el.querySelector('label'),input=label.control||
        Array.from(el.querySelectorAll('[aria-labelledby]')).find(e=>e.getAttribute('aria-labelledby').split(' ').includes(label.id));
      if(!input||!el.contains(input))throw Error('Label not bound '+i);
      const description=(input.getAttribute('aria-describedby')||'').split(' ').filter(Boolean)
       .map(id=>document.getElementById(id).textContent).join(' ');
      const height=input.closest('.fui-Combobox,.fui-Dropdown,.fui-SpinButton,.fui-Slider,.fui-SearchBox')?.getBoundingClientRect().height;
      return [label.firstChild.textContent,description,!!input.required||input.getAttribute('aria-required')==='true',
        input.getAttribute('aria-invalid')==='true',height||0,!!el.querySelector('[role=alert]')];
     });
    },c);
    assert.equal(c.dom.length,kinds.length);
    assert.ok(c.dom.every((row,i)=>row[0]==='Item '+i));
    cases.push(c);
   }
  const cdp=await page.context().newCDPSession(page);
  await cdp.send('Accessibility.enable');
  for(const required of [false,true])for(const hint of [undefined,'Hint'])
   for(const state of [undefined,'error','warning','success','none'])
    for(const [message,role] of [[undefined],[''],['Check'],['Revised'],['Quiet','note'],['Urgent','alert']]){
     const update={state,message,hint,role,required};
     await page.evaluate(o=>updateField(o),update);
     const {nodes}=await cdp.send('Accessibility.getFullAXTree');
     const input=nodes.find(n=>n.role.value==='textbox');
     const prop=name=>input.properties.find(p=>p.name===name)?.value.value;
     const live=nodes.find(n=>n.role.value==='alert');
     const dom=[input.description?.value??'',prop('required')===true,prop('invalid')==='true',
       live?.properties.find(p=>p.name==='live')?.value.value==='assertive'];
     updates.push({update,dom});
    }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'chrome.json'),JSON.stringify(cases));
 const slint=require('slint-ui'),errors=[];
 for(const override of [false,true])for(const extra of [false,true]){
  const src=compile(`
   import {RField,FieldSize,ValidationState,RInput} from "../base/field.slint";
   import {RSearchBox} from "../base/search.slint";
   import {RTextArea} from "../base/inputs.slint";
   import {RSelect} from "../base/select.slint";
   import {RSpinButton} from "../base/spin.slint";
   import {RCheckBox} from "../base/checkbox.slint";
   import {RSwitch} from "../base/switch.slint";
   import {RRadioGroup} from "../base/radio.slint";
   import {RSwatchPicker} from "../base/swatch.slint";
   import {RTagPickerInput} from "../base/tag-picker.slint";
   import {RSlider} from "../base/slider.slint";
   import {REditableCombobox,RFluentDropdown} from "../base/combobox.slint";
   export component Probe inherits Window {
    in property <FieldSize> size;
    in property <ValidationState> state;
    in property <bool> mandatory;
    ${types.map((type,i)=>`
     field${i} := RField {
      label: "Item ${i}"; hint:"Hint"; validation:root.state; required:root.mandatory;
      message: root.state == none ? "" : "Check"; size:root.size;
      control${i} := ${type} {
       ${extra?'description:"Local";':''}
       ${override?'invalid: false; required: false;':''}
      }
     }
     out property <string> label${i}:control${i}.${[7,8].includes(i)?'accessible-name':'label'};
     out property <string> help${i}:control${i}.effective-description;
     out property <bool> req${i}:control${i}.required;
     out property <bool> err${i}:control${i}.invalid;
     out property <bool> live${i}:field${i}.live-message;
     out property <float> height${i}:${i===12?'control12.preferred-height/1px':i<3||i>6?'0':i<5?'control'+i+'.small ? 24 : 32':'control'+i+'.height/1px'};
    `).join('')}
   }`);
  const ui=new (slint.loadSource(src,path.resolve(__dirname,'field-associations.slint'),{style:'fluent',quiet:true}).Probe)();
  for(const c of cases.filter(c=>c.override===override&&c.extra===extra)){
   ui.size=c.size;ui.state=c.state;ui.mandatory=c.required;
   c.native=c.dom.map((row,i)=>{
    const actual=['label','help','req','err','height','live'].map(k=>ui[k+i]);
    if(JSON.stringify(actual)!==JSON.stringify(row))errors.push([kinds[i],c.size,c.state,c.required,c.extra,c.override,row,actual]);
    return actual;
   });
  }
 }
 for(const explicit of [false,true])for(const override of [false,true]){
 const Dynamic=slint.loadSource(compile(`
  import { RInput, RField, ValidationState } from "../base/field.slint";
  export component Probe inherits Window {
   in property <bool> mandatory;
   in property <bool> has-message;
   in property <string> message;
   in property <string> hint;
   in property <string> role;
   in property <ValidationState> state;
   field := RField {
    label:"Name"; required:root.mandatory; message:root.message; message-slot:root.has-message;
    ${explicit?'validation:root.state;':''}
    hint:root.hint;
    ${override?'message-alert:root.role=="alert";':''}
    input := RInput {}
   }
   out property <string> help:input.effective-description;
   out property <bool> mandatory-input:input.required;
   out property <bool> error:input.invalid;
   out property <bool> live:field.live-message;
  }`),path.resolve(__dirname,'field-live.slint'),{style:'fluent',quiet:true}).Probe;
 const probe=new Dynamic();
 for(const row of updates){
  const {state,message,hint,role,required}=row.update;
  if((state!==undefined)!==explicit || (role!==undefined)!==override)continue;
  probe.mandatory=required;probe.has_message=message!==undefined;probe.message=message??'';
  probe.hint=hint??'';probe.role=role??'';probe.state=state??'none';
  row.native=[probe.help,probe.mandatory_input,probe.error,probe.live];
  if(JSON.stringify(row.native)!==JSON.stringify(row.dom))errors.push(row);
 }
 }
 assert.equal(updates.filter(row=>row.native).length,120);
 fs.writeFileSync(path.join(dir,'updates.json'),JSON.stringify(updates));
 console.log(updates.length,'accessibility tree comparisons');
 fs.writeFileSync(path.join(dir,'result.json'),JSON.stringify(cases));
 console.log(cases.length*kinds.length,'associations',errors.length,'differences',errors.slice(0,3));
 assert.equal(cases.length,96);assert.equal(errors.length,0);
}
main().catch(e=>{console.error(e);process.exitCode=1});
