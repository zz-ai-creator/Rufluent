const {chromium}=require('playwright-core');
const path=require('node:path'),assert=require('node:assert/strict');
const disabled=process.argv.includes('--disabled');
const accessible=process.argv.includes('--accessible-icons');
const toggle=accessible||process.argv.includes('--toggle-icons');
const icons=toggle||process.argv.includes('--icons');
const appearances=['secondary','primary','outline','subtle','transparent'];
const slots=process.argv.includes('--menu-slots');
const menu=slots||process.argv.includes('--menu');
const plain=icons||menu||process.argv.includes('--plain');
const component=toggle?'RToggleButton':menu?'RMenuButton':plain?'RFluentButton':'RCompoundButton';
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {${toggle?"ToggleButton":menu?"MenuButton":plain?"Button":"CompoundButton"} as Control,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.querySelector('#root'));
 window.show=cases=>flushSync(()=>root.render(<>
 {cases.map(({size,label,description,rtl,after,icon,width,hidden,appearance,checked},i)=>
  <FluentProvider key={i} dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <Control disabled={${disabled}} appearance={appearance} ${accessible?'checked={checked} isAccessible':toggle?'checked={checked}':''} ${icons?'aria-label="Options"':''} ${slots?'menuIcon={hidden?null:undefined} aria-label={label||"Options"}':''} size={size} iconPosition={after?'after':'before'} icon={icon?<svg viewBox="0 0 40 40" width="1em" height="1em"><circle cx="20" cy="20" r="12" fill="currentColor"/></svg>:undefined}
     style={{width,position:"absolute",left:8+180*(i%7),top:8+120*Math.floor(i/7)}} ${plain?"":"secondaryContent={description||undefined}"}>{label||undefined}</Control>
  </FluentProvider>)}</>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  for(const percent of [100,125,150]){
  const page=await browser.newPage({deviceScaleFactor:percent/100,viewport:{width:1260,height:2160}});
  await page.setContent('<!doctype html><div id="root"></div>');
  await page.addScriptTag({content:code});
  const cases=[];
  for(const rtl of [false,true])for(const after of [false,true])for(const size of ['small','medium','large'])for(const icon of [true,false])
   for(const description of ['Save a copy','','Save a separate copy of this document',null])
    if(description!==null||icon)cases.push({size,rtl,after,label:description===null?'':'Save',description:description||'',icon,width:description?.length>20?160:undefined});
  for(const rtl of [false,true])for(const size of ['small','medium','large'])for(const icon of [false,true])
    cases.push({size,rtl,after:false,label:'',description:'Save a copy',icon});
  for(const rtl of [false,true])for(const size of ['small','medium','large'])for(const icon of [false,true])
   for(const after of [false,true])cases.push({size,rtl,after,icon,label:'Save a copy',description:'New file',width:148});
  if(plain){
   cases.length=0;
   for(const rtl of [false,true])for(const size of ['small','medium','large'])
    for(const after of [true,false])for(const icon of [false,true])
     for(const [label,width] of [['Save',128],['Save a separate copy',140],['Save another version',160],['Save a copy',120],['Save a separate copy',164]])
      cases.push({rtl,size,after,icon,label,width,description:''});
  }
  if(slots){
   cases.length=0;
   for(const rtl of [false,true])for(const size of ['small','medium','large'])
    for(const hidden of [false,true])for(const icon of [false,true])
     for(const [label,width] of [['',undefined],['',64],['Save',undefined],['',16],['Save a copy',140]])
      cases.push({rtl,size,hidden,icon,label,width,after:false,description:''});
  }
  if(icons){
   cases.length=0;
   for(const rtl of [false,true])for(const size of ['small','medium','large'])
    for(const appearance of appearances)for(const width of [16,64])for(const state of [true,false])
     cases.push({size,rtl,appearance,width,checked:toggle&&state,after:!toggle&&state,icon:true,label:'',description:''});
  }
  const results=await page.evaluate(cases=>{
   window.show(cases);
   return Array.from(document.querySelectorAll('button'),el=>{
    const b=el.getBoundingClientRect(),style=getComputedStyle(el);
    const children=['icon','contentContainer','secondaryContent','menuIcon'].map(key=>{
     const n=el.querySelector('.fui-'+(el.classList.contains('fui-ToggleButton')?'ToggleButton':el.classList.contains('fui-MenuButton')?'MenuButton':el.classList.contains('fui-Button')?'Button':'CompoundButton')+'__'+key);
     if(!n)return null;
     const r=n.getBoundingClientRect(),c=getComputedStyle(n);
     return [r.x-b.x,r.y-b.y,r.width,r.height,c.marginRight,c.fontSize,c.lineHeight,c.fontWeight];
    });
    return [b.width,b.height,style.padding,style.fontSize,style.lineHeight,style.fontWeight,...children];
   });
  },cases);
  const fs=require('node:fs'),dir=path.resolve(__dirname,'../.local/compound-button');
  fs.mkdirSync(dir,{recursive:true});
  await page.screenshot({path:path.join(dir,`react-${percent}.png`)});
  fs.writeFileSync(path.join(dir,`boxes-${percent}.json`),JSON.stringify(results.map(r=>r.slice(0,2))));
  if(percent===100)fs.writeFileSync(path.join(dir,'sample.slint'),`
   import {${component},ButtonSize,ButtonAppearance} from "../../base/fluent-buttons.slint";
   struct Item {appearance:ButtonAppearance, checked:bool, hidden:bool, extent:length, label:string, description:string, size:ButtonSize, rtl:bool, after:bool, icon:bool}
   export component Sample inherits Window {
    width:1260px; height:2160px; background:white;
    private property <[Item]> items: [
      ${cases.map(c=>`{appearance:ButtonAppearance.${c.appearance||'secondary'},checked:${!!c.checked},hidden:${!!c.hidden},extent:${c.width||0}px,label:"${c.label}",description:"${c.description}",size:ButtonSize.${c.size},rtl:${c.rtl},after:${c.after},icon:${c.icon}}`).join(',\n')}
    ];
    for item[i] in root.items: HorizontalLayout {
      x:8px+180px*mod(i,7); y:8px+120px*floor(i/7);
      width:item.extent>0px ? item.extent : child.preferred-width; height:child.preferred-height;
      child := ${component} {
      enabled:${!disabled}; is-accessible:${accessible}; appearance:item.appearance; checked:item.checked;
      label:item.label; description:item.description; size:item.size; rtl:item.rtl;
      icon-after:item.after; icon-slot:item.icon; menu-icon-visible:!item.hidden;
      if item.icon: Rectangle { width:${plain?"item.size == ButtonSize.large ? 14.4px : 12px":"24px"}; height:self.width; border-radius:self.width/2; background:child.icon-ink; }
      }
    }
   }`);
  if(percent!==100){await page.close();continue;}
  const {Probe}=require('slint-ui').loadSource(`
   import {${component},ButtonSize,ButtonAppearance} from "../base/fluent-buttons.slint";
   export component Probe inherits Window {
    in property <bool> rtl;
    in property <bool> after;
    in property <bool> slot;
    in property <bool> hidden;
    in property <int> scale;
    in property <int> variant;
    in property <bool> selected;
    in property <length> extent;
    in property <string> label;
    in property <string> description;
    HorizontalLayout {
     width:root.extent > 0px ? root.extent : b.preferred-width; height:b.preferred-height;
     b := ${component} {
     appearance:[${appearances.map(a=>'ButtonAppearance.'+a).join(',')}][root.variant];
     enabled:${!disabled}; is-accessible:${accessible}; checked:root.selected;
     size:[ButtonSize.small,ButtonSize.medium,ButtonSize.large][root.scale];
     label:root.label; description:root.description; icon-slot:root.slot; menu-icon-visible:!root.hidden;
     ${slots||icons?'aria-label: root.label == "" ? "Options" : root.label;':''}
     rtl:root.rtl; icon-after:root.after;
     }
    }
    out property <string> name:b.aria-label;
    out property <[length]> metrics:[b.width,b.height,b.icon-x,b.icon-y,b.icon-extent];
   }`,path.join(__dirname,'compound-button.slint'),{quiet:true,style:'fluent'});
  const ui=new Probe();
  let max=0;
  for(const [index,c] of cases.entries()){
   Object.assign(ui,{variant:appearances.indexOf(c.appearance||"secondary"),selected:!!c.checked,rtl:c.rtl,after:c.after,slot:c.icon,hidden:!!c.hidden,scale:['small','medium','large'].indexOf(c.size),
      label:c.label,description:c.description,extent:c.width||0});
   const button=page.locator('button').nth(index);
   assert.equal(await button.and(page.getByRole('button',{name:ui.name,exact:true})).count(),1,JSON.stringify([index,ui.name,await button.ariaSnapshot()]));
   assert.equal(await button.isDisabled(),disabled);
   if(toggle)assert.equal(await button.getAttribute('aria-pressed'),String(c.checked));
   if(slots)assert.equal(!!results[index][9],!c.hidden&&(!c.icon||!!c.label));
   const expected=results[index].slice(0,2);
   if(c.icon)expected.push(...results[index][6].slice(0,3));
   const actual=Array.from(ui.metrics).slice(0,expected.length);
   const error=Math.max(...actual.map((v,i)=>Math.abs(v-expected[i])));
   if(error>1)console.log(index,actual,expected);
   max=Math.max(max,error);
  }
  console.log(cases.length,component,'layouts, maximum difference',max);
  assert.ok(max<=1);
  await page.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
