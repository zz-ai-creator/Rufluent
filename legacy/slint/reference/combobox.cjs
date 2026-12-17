const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const direction=process.argv.includes('--direction');
const partial=direction||process.argv.includes('--partial');
const editing=process.argv.includes('--editing');
const dir=path.resolve(__dirname,direction?'../.local/combo-direction':partial?'../.local/combo-partial':editing?'../.local/combo-editing':'../.local/combobox');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'combobox.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const multi of [false,true])for(const freeform of [false,true])for(const rtl of partial?[false,true]:[freeform]){
  const id=tests.length,scheme=multi?1:0,cfg={id,scheme,rtl,multi,freeform};
  const p=await browser.newPage({viewport:{width:300,height:320}});
  await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('.fui-Combobox');
  const steps=[];
  const queries=['Tab','Space','d','Space','Escape','Control+a','Backspace','r','e','Space','v','Escape'];
  for(const text of ['\u00a0Des\u3000',' '.repeat(96)+'Mo','\ufeffRev\u2009','\u200bDes','\u2003\u3000','De sign']){
   queries.push('Control+a','insert:'+text,'Control+a','Backspace','ArrowDown','insert:'+text,'Escape');
  }
  queries.push('Control+a','Backspace','ArrowDown','ArrowDown','ArrowDown','Space','Escape',
   'Control+a','Backspace','r','ArrowDown','Space','Escape','Control+a','Backspace','Enter','Escape');
  const selections=['Tab'];
  for(const text of ['Review','A中B','A😀B','Ae\u0301B','A👩‍💻B','A🇨🇳B','שלום','مرحبا','AשלוםB','AمرحباB']){
   const next=rtl?'ArrowLeft':'ArrowRight',prev=rtl?'ArrowRight':'ArrowLeft';
   const extend=k=>'Shift+'+k;
   for(const seq of direction?[
    ['Home',next,extend(next),extend(prev),extend(prev),next],
    ['End',prev,extend(prev),extend(next),extend(next),prev],
    ['Home',next,'Shift+End','Shift+Home',prev],
    ['End',prev,'Shift+Home','Shift+End',next]
   ]:[
    ['Home','ArrowLeft','Shift+ArrowLeft','x'],
    ['End','ArrowRight','Shift+ArrowRight','Delete'],
    ['Home','ArrowRight','Shift+ArrowRight','x'],
    ['End','ArrowLeft','Shift+ArrowLeft','Delete'],
    ['Home','ArrowRight','Delete'],
    ['End','ArrowLeft','Backspace'],
    ['Home','ArrowRight','Shift+End','x'],
    ['End','ArrowLeft','Shift+Home','x']
   ])selections.push('Control+a','insert:'+text,...seq,'Escape');
  }
  for(const key of partial?selections:editing?queries:'base Tab ArrowDown ArrowDown Enter ArrowDown Enter Escape Control+a r e Escape Control+a p Enter Control+a z Tab click:input click:outside click:icon click:option click:outside'.split(' ')){
   let pointer;
   if(key.startsWith('insert:'))await p.keyboard.insertText(key.slice(7));
   else if(key.startsWith('click:')){
    pointer={'click:input':[150,36],'click:outside':[10,295],'click:icon':[rtl?45:255,36],'click:option':[128,174]}[key];
    await p.mouse.click(...pointer);
   }else if(key!=='base')await p.keyboard.press(key);
   if(!direction)await p.waitForTimeout(partial?8:editing?45:120);
   const state=await p.evaluate(()=>{
    const e=document.querySelector('input');
    const active=e.getAttribute('aria-activedescendant');
    return {direction:e.selectionDirection,range:[e.selectionStart,e.selectionEnd],open:e.getAttribute('aria-expanded')==='true',text:e.value,active:active||'',events:events.join('/'),focus:document.activeElement===e};
   });
   steps.push({key,pointer,...state});
   if(!partial&&!editing&&['base','r'].includes(key))await p.screenshot({path:path.join(dir,id+'-'+key+'.png')});
  }
  console.log(id,steps.slice(-6).map(s=>s.key+'='+s.text+','+(s.open?'o':'-')+s.active+','+s.events).join(' '));
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
