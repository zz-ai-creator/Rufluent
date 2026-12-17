const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const utf8=require('../tools/utf8.cjs'),{chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/label-languages');
fs.mkdirSync(dir,{recursive:true});
const cases=[];
for(const [lang,text] of [['en','Review project details'],['zh','文件位置和项目名称'],['ja','ファイルの場所と名前'],['ko','프로젝트 파일 위치'],['ar','اسم ملف المشروع']]){
 for(const mark of ['*','(required)'])for(const width of [105,140,288,105])
  cases.push({lang,text,mark,width,rtl:lang==='ar'});
}
// Keep the width and font fixed while changing only the marker or caption.
for(const width of [105,288])for(const [text,mark] of [
 ['Name','*'],['Name','(required)'],['Name',null],['Name','*'],
 ['Review project details','*'],['Review project details',null],
 ['Review project details','(required)'],['Review project details','*'],['Name','*']
])cases.push({lang:'en',text,mark,width,rtl:false});
async function reference(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
  import React from 'react';
  import {createRoot} from 'react-dom/client';
  import {flushSync} from 'react-dom';
  import {FluentProvider,Field,Input,Label,webLightTheme} from '@fluentui/react-components';
  const root=createRoot(document.getElementById('root'));
  window.show=({rtl,mark,text,width,lang})=>flushSync(()=>root.render(
   <FluentProvider theme={webLightTheme} lang={lang} dir={rtl?'rtl':'ltr'}>
    <Label required={mark} style={{display:'block',width}}>{text}</Label>
    <Field required label={{children:text,required:mark||false}} style={{width}}>
      <Input style={{minWidth:0}}/>
    </Field>
   </FluentProvider>));`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage({viewport:{width:320,height:160}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  const session=await page.context().newCDPSession(page);
  await session.send('DOM.enable');await session.send('CSS.enable');
  const doc=await session.send('DOM.getDocument');
  for(const c of cases){
   c.expected=await page.evaluate(o=>{
   show(o);
   const label=document.querySelector('label'),box=label.getBoundingClientRect();
   const mark=document.querySelector('.fui-Label__required');
   const field=document.querySelector('.fui-Field'),f=field.getBoundingClientRect();
   const control=field.querySelector('input');
   const metrics=[f.height,control.closest(".fui-Input").getBoundingClientRect().top-f.top,Number(control.required)];
   const required=field.querySelector('.fui-Label__required');
   if(required){
    const range=document.createRange();range.selectNodeContents(required);
    const rect=range.getBoundingClientRect();
    metrics.push(rect.left-f.left,rect.width);
   }else metrics.push(0,0);
   if(!mark)return [box.height,0,0,...metrics];
   const range=document.createRange();range.selectNodeContents(mark);
   const r=range.getBoundingClientRect();
   return [box.height,r.left-box.left,r.width,...metrics];
  },c);
   const {nodeId}=await session.send('DOM.querySelector',{nodeId:doc.root.nodeId,selector:'label'});
   c.fonts=(await session.send('CSS.getPlatformFontsForNode',{nodeId})).fonts;
  }
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/field.slint');
 const src=utf8.read(file).replace('    caption := RLabel {',`
    out property <length> marker-left: caption.required ? caption.x + caption.required-x : 0px;
    out property <length> marker-width: caption.mark-width;
    out property <length> control-top: slot.y;
    caption := RLabel {`)
   .replace('private property <length> required-x:', 'out property <length> required-x:')
   .replace('private property <length> mark-width:', 'out property <length> mark-width:')+`
 export component Probe inherits Window {
    width: 320px; height: 160px;
    in property <string> content;
    in property <string> family;
    in property <bool> cjk;
    in property <string> mark;
    in property <float> extent;
    in property <bool> rtl;
    out property <float> block: label.height/1px;
    out property <float> left: label.required ? label.required-x/1px : 0;
    out property <float> advance: label.mark-width/1px;
    out property <float> field-height: field.height/1px;
    out property <float> control-top: field.control-top/1px;
    out property <float> marker-left: field.marker-left/1px;
    out property <float> marker-width: field.marker-width/1px;
    out property <bool> mandatory: field.required;
    field := RField {
        x: 0px; y: 0px; width: root.extent*1px; height: self.preferred-height;
        label: root.content; label-font-family: root.family; label-break-before-required: root.cjk;
        required: true; label-required: root.mark != ""; label-required-text: root.mark; rtl: root.rtl;
        control := Rectangle { y: 0px; height: 32px; }
    }
    label := RLabel {
        x: 0px; y: 0px; width: root.extent*1px; height: self.preferred-height;
        text: root.content; font-family: root.family; break-before-required: root.cjk; required: root.mark != ""; required-text: root.mark; rtl: root.rtl;
    }
 }`;
 const ui=new (slint.loadSource(src,file,{style:'fluent',quiet:true}).Probe)();
 ui.show();slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const c of cases){
   ui.cjk=['zh','ja','ko'].includes(c.lang);
   ui.family=({zh:'Microsoft YaHei',ja:'Yu Gothic'})[c.lang]||'Segoe UI';
   ui.content=c.text;ui.mark=c.mark||'';ui.rtl=c.rtl;ui.extent=c.width;
   await new Promise(r=>setTimeout(r,80));
   c.actual=[ui.block,ui.left,ui.advance,ui.field_height,ui.control_top,Number(ui.mandatory),ui.marker_left,ui.marker_width];
   c.error=Math.max(...c.expected.map((v,i)=>Math.abs(v-c.actual[i])));
  }
 }finally{ui.hide();slint.quitEventLoop()}
 fs.writeFileSync(path.join(dir,'layouts.json'),JSON.stringify(cases,null,2));
 assert.equal(cases.length,58);
 const failed=cases.filter(c=>!(c.error<=1/64));
 console.log(cases.length,'layouts',failed.length,'differences',failed.slice(0,2));
 assert.equal(failed.length,0);
}
reference().then(native).catch(e=>{console.error(e);process.exitCode=1});
