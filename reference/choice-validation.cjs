const assert=require('node:assert/strict'),path=require('node:path');
const {chromium}=require('playwright-core');
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Checkbox,Switch,RadioGroup,Radio,Select} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.compare=({checked,disabled,required,focusable,id})=>{
  const props={disabled,required};
  flushSync(()=>root.render(<FluentProvider theme={webLightTheme}><form key={id}>
   <Select {...props} defaultValue={checked?'yes':''}><option value="">Choose</option><option value="yes">Yes</option></Select>
   <Checkbox {...props} defaultChecked={checked}/>
   <Switch {...props} disabledFocusable={focusable} defaultChecked={checked}/>
   <RadioGroup {...props} defaultValue={checked?'yes':undefined}><Radio value="yes"/><Radio value="no"/></RadioGroup>
  </form></FluentProvider>));
  return [...document.querySelectorAll('select,input')].slice(0,4).map(el=>{
   let count=0;
   el.addEventListener('invalid',()=>count++);
   return ['', 'Invalid 選択 😀', ''].map(message=>{
    el.setCustomValidity(message);
    return [el.willValidate,el.validationMessage,el.validity.customError,el.checkValidity(),count];
   });
  });
 };`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function run(){
 const cases=[];
 for(const lang of ['en-US','zh-CN','zh-TW','ja-JP','ko-KR']){
  const browser=await chromium.launch({channel:'chrome',args:['--lang='+lang]});
  try{
   const page=await browser.newPage();
   await page.setContent('<div id="root"></div>');
   await page.addScriptTag({content:code});
   for(const checked of [true,false])for(const disabled of [true,false])
    for(const required of [true,false])for(const focusable of [true,false]){
     const c={lang,checked,disabled,required,focusable,id:cases.length};
     cases.push({...c,expected:await page.evaluate(c=>window.compare(c),c)});
    }
  }finally{await browser.close()}
 }
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 let checks=0;
 for(const [index,[file,type,props]] of [
  ['select','RSelect','options:[{value:"",label:"Choose"},{value:"yes",label:"Yes"}]; index:root.chosen ? 1 : 0;'],
  ['checkbox','RCheckBox','checked:root.chosen;'],
  ['switch','RSwitch','checked:root.chosen; disabled-focusable:root.focusable;'],
  ['radio','RRadioGroup','options:[{value:"yes",label:"Yes"},{value:"no",label:"No"}]; value:root.chosen ? "yes" : "";']
 ].entries()){
  const Probe=slint.loadSource(`
   import { ${type} } from "../base/${file}.slint";
   export component Probe inherits Window {
    in property <string> locale;
    in property <bool> chosen;
    in property <bool> available;
    in property <bool> mandatory;
    in property <bool> focusable;
    in-out property <string> error;
    out property <bool> validates:control.will-validate;
    out property <string> message:control.validation-message;
    out property <bool> custom:control.custom-error;
    out property <int> failures;
    public function check()->bool {return control.check-validity();}
    control := ${type} {
     ${props}
     lang:root.locale; required:root.mandatory; enabled:root.available;
     custom-validity <=> root.error;
     validation-failed=>{root.failures+=1;}
    }
   }`,path.join(__dirname,'choice-probe.slint'),{style:'fluent',quiet:true}).Probe;
  for(const c of cases){
   if(c.focusable&&type!=='RSwitch')continue;
   const ui=new Probe({locale:c.lang,chosen:c.checked,available:!c.disabled,mandatory:c.required,focusable:c.focusable});
   for(const [i,error] of ['', 'Invalid 選択 😀', ''].entries()){
    ui.error=error;
    const valid=ui.check();
    const actual=[ui.validates,ui.message,ui.custom,valid,ui.failures];
    const expected=c.expected[index][i];
    assert.deepEqual(actual,expected,JSON.stringify({type,id:c.id,error,actual,expected}));
    checks++;
   }
  }
 }
 console.log(checks,'choice validation snapshots matched');
}
run().catch(e=>{console.error(e);process.exitCode=1});
