const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
if(process.env.RUFLUENT_MENU_LOG){
 const log=process.env.RUFLUENT_MENU_LOG;
 console.log=console.error=(...args)=>fs.appendFileSync(log,require('node:util').format(...args)+'\n');
}
const slint=require('slint-ui');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-trigger.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const file=path.resolve(__dirname,'../gallery/only-menu-trigger.slint');
const names={ContextMenu:'Menu',F10:'F10',Shift:'Shift',Tab:'Tab','Shift+Tab':'Backtab',ArrowRight:'RightArrow',ArrowLeft:'LeftArrow',ArrowDown:'DownArrow',ArrowUp:'UpArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.values(names).map(k=>'out property <string> k'+k+':Key.'+k+';').join('\n');
const src=fs.readFileSync(file,'utf8').replace('inherits Window {','inherits Window {'+fields);
async function run(){
 const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).TriggerExample;
 const browser=await chromium.launch({channel:'chrome'});
 const errors=[],cases=[];
 let total=0;
 try{
  for(const arrow of [false,true])for(const first of ['ArrowDown','Enter','Space'])for(const last of ['Tab','Shift+Tab','Backtab','Escape','letters','link','lockedLink','persistentLink','context']){
   const link=last.endsWith('Link')||last==='link';
   if(link&&first==='ArrowDown')continue;
   if((last==='letters'||last==='context')&&first!=='ArrowDown')continue;
   const p=await browser.newPage({viewport:{width:320,height:280}});
   await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
   await p.addScriptTag({content:code});
   const config={arrow,traversal:true,context:last==='context',lockedLink:last==='lockedLink',persist:last==='persistentLink'},steps=[],trace=[];
   cases.push({...config,steps,trace});
   await p.evaluate(o=>show(o),config);await p.waitForSelector('button');
   const ui=new Probe({arrow,context:config.context,traversal:true,locked_link:config.lockedLink,persist:config.persist}),send=e=>ui.window.dispatchEvent(e);
   ui.show();
   try{
    await p.waitForTimeout(80);
    send({type:'window-active-changed',active:true});
    const resume=last==='Escape'?[]:[last==='Tab'?'Shift+Tab':'Tab'];
    const keys=config.context?
     ['Tab','Tab','ArrowDown','Space','Enter','Shift+F10','ArrowDown','Enter','ContextMenu','End','Escape']:link?['Tab','Tab','ArrowDown','End',first,'Escape']:last==='letters'?
     ['Tab','Tab',first,'s','c','n','s','ArrowRight','ArrowLeft','End','l','Enter','Escape','ArrowDown','l','Enter','Home','g','Enter']:
     ['Tab','Tab',first,'ArrowUp','Home','End',last,...resume,'ArrowDown','ArrowDown','Enter'];
    for(const key of keys){
     await p.keyboard.press(key==='Backtab'?'Shift+Tab':key);
     const sequence=key==='Backtab'?[ui.kBacktab]:key.split('+').map(k=>k.length===1?k:ui['k'+names[k]]);
     steps.push(sequence.slice());
     for(const text of sequence)send({type:'key-pressed',text});
     for(const text of sequence.reverse())send({type:'key-released',text});
     await p.waitForTimeout(125);
     const expected=await p.evaluate(()=>{
      const items=Array.from(document.querySelectorAll('[role=menuitem]'));
      const current=items.length?String(items.indexOf(document.activeElement)):document.activeElement.tagName==='BUTTON'?document.activeElement.textContent:'other';
      return [current,window.events.join('-'),location.hash];
     });
     trace.push(expected);total++;
     if(ui.current!==expected[0]||ui.trace!==expected[1]||ui.destination!==expected[2])errors.push([arrow,first,last,key,ui.current,ui.trace,ui.destination,expected]);
    }
    if(link){
     assert.equal(trace[3][0],'4');
     const active=config.persist||config.lockedLink?'4':'Actions';
     assert.deepEqual(trace[4],[active,config.lockedLink?'':'guide',config.lockedLink?'':'#guide']);
    }
   }finally{ui.hide();await p.close()}
  }
 }finally{await browser.close()}
 console.log(total,'states',errors.length,'differences',JSON.stringify(errors.slice(0,8)));
 assert.equal(total,390);assert.equal(errors.length,0);
 if(process.argv.includes('--native'))require('./compiled-form.cjs')('menu-traversal',cases);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
