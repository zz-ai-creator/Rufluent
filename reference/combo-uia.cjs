const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/combo-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,Dropdown,Combobox,Option} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=(name,dir)=>{
  if(name==='Restricted'){
   root.render(<FluentProvider dir={dir} theme={webLightTheme}>
    {['Read only','Disabled'].map((label,i)=><Combobox key={label} aria-label={label} readOnly={i===0} disabled={i===1} defaultValue="Design"><Option>Design</Option></Combobox>)}
   </FluentProvider>);
   return;
  }
  const files=name==='Files',Control=files?Combobox:Dropdown;
  const items=files?['Design','Assets','Export','Review','Publish']:['Design','Archive','Review','Publish'];
  root.render(<FluentProvider dir={dir} theme={webLightTheme}>
   <Control clearable={name==='Stage'} aria-label={name} multiselect={name==='Stages'}>
    {items.map((s,i)=><Option key={s} disabled={i===1}>{s}</Option>)}
   </Control></FluentProvider>);
 };
`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  for(const dirName of ['ltr','rtl']){
   const tests={};
   for(const name of ['Stage','Stages','Files']){
    const p=await browser.newPage();
    await p.setContent('<div id="root"></div>');
    await p.addScriptTag({content:code});
    await p.evaluate(args=>show(...args),[name,dirName]);
    const box=p.getByRole('combobox',{name});
    const snapshot=async()=>({
     open:await box.getAttribute('aria-expanded')==='true',
     value:await box.evaluate(el=>el.value||el.textContent||''),
     options:await p.getByRole(name==='Stages'?'menuitemcheckbox':'option').evaluateAll(els=>els.map(el=>[el.textContent,el.getAttribute('aria-disabled')!=='true',(el.getAttribute('aria-selected')??el.getAttribute('aria-checked'))==='true']))
    });
    const steps=tests[name]=[await snapshot()];
    await box.click();

    steps.push(await snapshot());
    await p.getByRole(name==='Stages'?'menuitemcheckbox':'option').nth(2).click();
    steps.push(await snapshot());
    if(!steps.at(-1).open)await box.press('ArrowDown');
    steps.push(await snapshot());
    await box.press('Escape');
    steps.push(await snapshot());
    assert.deepEqual(steps.map(s=>s.open),[false,true,name==='Stages',true,false]);
    if(name==='Stage'){
     const clear=p.getByRole('button',{name:'Clear selection'});
     await box.focus();
     await box.press('Tab');
     assert.ok(await clear.evaluate(el=>el===document.activeElement));
     assert.deepEqual(await clear.evaluate(el=>{
      const s=getComputedStyle(el,'::after');
      return [el.offsetWidth,el.offsetHeight,s.borderTopWidth,s.borderRadius,s.top];
     }),[20,20,'2px','4px','-2px']);
     await clear.press('Enter');
     assert.ok(await box.evaluate(el=>el===document.activeElement));
     steps.push(await snapshot());
    }
    if(name==='Files'){
     for(const text of ['Re','审核','12','', 'Publish']){
      await box.fill(text);
      steps.push({...await snapshot(),text});
     }
     await box.click();
     steps.push({...await snapshot(),expand:true});
     await box.fill('Rev');
     steps.push({...await snapshot(),text:'Rev'});
     await box.press('Escape');
     steps.push({...await snapshot(),collapse:true});
    }
    await p.close();
   }
   const restricted=await browser.newPage();
   await restricted.setContent('<div id="root"></div>');
   await restricted.addScriptTag({content:code});
   await restricted.evaluate(dir=>show('Restricted',dir),dirName);
   await restricted.getByRole('combobox').first().waitFor();
   tests.restricted=await restricted.getByRole('combobox').evaluateAll(els=>els.map(el=>[el.getAttribute('aria-label'),el.value,!el.disabled,el.readOnly]));
   assert.equal(tests.restricted.length,2);
   await restricted.close();
   fs.writeFileSync(path.join(dir,dirName+'.json'),JSON.stringify(tests));
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
