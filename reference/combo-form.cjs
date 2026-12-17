const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=[];
for(const button of [false,true])for(const multi of [false,true])for(const rtl of [false,true])for(const disabled of [false,true]){
 const steps=[null,'ArrowDown','Enter','ArrowDown','ArrowDown','ArrowDown','Enter','Escape'];
 if(!multi)steps.push('clear');
 if(!button)steps.push('z','Escape');
 else steps.push('Space','End','Home','PageDown','PageUp','r','e','Enter','Escape','Space','End','Tab');
 cases.push({button,multi,rtl,disabled,steps});
}
for(const rtl of [false,true])for(const key of ['Enter','Space']){
 cases.push({button:true,multi:false,rtl,disabled:false,steps:[null,'ArrowDown','Enter','Tab',key,'ArrowDown','Enter','Tab',key]});
}
for(const free of [false,true])for(const multi of [false,true])for(const rtl of [false,true])
 for(const mode of ['normal','read-only','disabled']){
  cases.push({button:false,free,multi,rtl,disabled:mode==='disabled',locked:mode==='read-only',
   min:3,max:4,pattern:'[a-zA-Z]+',
   steps:[null,'z','reset','x','1','a','b','custom','reset','clear-error','Escape','ArrowDown','Enter','reset','Tab']});
 }
for(const locked of [false,true])for(const free of [false,true]){
 cases.push({button:false,free,locked,multi:false,rtl:false,disabled:false,
  steps:[null,'Space','Escape','Backspace','Escape','Delete','Escape','r','Enter','Backspace','Escape','ArrowDown','Enter','clear']});
}
for(const multi of [false,true])for(const free of [false,true]){
 cases.push({button:false,free,multi,rtl:false,disabled:false,steps:[null,'Enter','Escape','z','Enter','Tab']});
}
for(const free of [false,true])for(const key of ['z','a']){
 cases.push({button:false,free,multi:false,rtl:false,disabled:false,
  steps:[null,'ArrowDown','Enter','Home',key,'Enter','Tab']});
}
for(const rtl of [false,true])for(const multi of [false,true])for(const max of [4,6,18]){
 cases.push({range:true,button:false,free:true,multi,rtl,disabled:false,min:3,max,
  steps:[null,'z','Backspace',{insert:'中😀a'},'range',{insert:'🇯🇵X'},'Backspace','reset','all',{insert:'中👍🏽'},'Backspace','reset','all',{insert:'中👨‍👩‍👧‍👦'},'Backspace']});
}
for(const rtl of [false,true])for(const multi of [false,true]){
 for(const steps of [
  [null,'r','e','Enter','Escape','ArrowDown','End','Tab'],
  [null,'ArrowDown','a','Enter','Home','End','ArrowUp','Enter','Escape'],
  [null,'ArrowUp','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowDown','Enter','Escape'],
  [null,'Space','p','Escape','ArrowDown','r','Enter','Escape']
 ])cases.push({button:true,multi,rtl,disabled:false,steps});
}
for(const button of [false,true])for(const multi of [false,true])for(const rtl of [true,false])for(const steps of [
  [null,'ArrowDown','ArrowDown','Shift+Tab'],
  [null,'ArrowDown','End','Shift+Tab'],
  [null,'ArrowDown','End','Tab'],
  [null,'r','Shift+Tab'],
  [null,'z','Tab'],
  [null,'Alt+ArrowDown','ArrowDown','Alt+ArrowUp','End','Alt+ArrowUp','Escape'],
  [null,'Alt+ArrowUp','Alt+ArrowDown','ArrowDown','Alt+ArrowUp','Tab'],
  [null,'ArrowDown','r','Alt+ArrowUp','Escape']
]) cases.push({button,multi,rtl,disabled:false,steps});
for(const multi of [false,true])for(const rtl of [false,true])for(const key of ['Enter','Space','Escape','Shift+Tab','Tab']){
 for(const free of [false,true])for(const steps of [[null,'Tab',key],[null,'z','Tab',key],[null,'ArrowDown','Enter','Tab',key]]){
  cases.push({button:false,free,multi,rtl,disabled:false,steps});
 }
}
for(const button of [false,true])for(const multi of [false,true])for(const rtl of [false,true]){
 for(const steps of [
  [null,'press','release','press','release'],
  [null,'Shift+Tab','press','release'],
  [null,'Shift+Tab','press','away','outside-up'],
  [null,'press','away','outside-up'],
  [null,'press','away','back','release'],
  [null,'press','inside','inside-up'],
  [null,'ArrowDown','Enter','press','away','back','release'],
  [null,'ArrowDown','Enter','press','release'],
  [null,'ArrowDown','Enter','press','away','outside-up'],
  [null,'z','press','release']
 ]) cases.push({button,multi,rtl,disabled:false,steps});
}
for(const button of [false,true])for(const multi of [false,true])for(const rtl of [false,true]){
 for(const row of [0,1,2,3]){
  const steps=[null,'ArrowDown',{row},'option-down','option-up'];
  if(multi||row===1)steps.push('ArrowUp','Enter','Escape');
  cases.push({button,multi,rtl,disabled:false,steps});
 }
 cases.push({button,multi,rtl,disabled:false,steps:[null,'ArrowDown',{row:2},'option-down',{row:3},'option-up','Escape']});
}
async function capture(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'combo-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   await p.evaluate(args=>window.mount(...args),[c,i]);c.trace=[];
   for(const key of c.steps){
    if(key?.row!=null){
     const box=await p.locator('.fui-Option').nth(key.row).boundingBox();
     await p.mouse.move(box.x+box.width/2,box.y+box.height/2);
    }else if(key==='option-down')await p.mouse.down();
    else if(key==='option-up')await p.mouse.up();
    else if(key==='press'){await p.mouse.move(c.rtl?43:257,40);await p.mouse.down()}
    else if(key==='away')await p.mouse.move(290,40);
    else if(key==='back')await p.mouse.move(c.rtl?43:257,40);
    else if(key==='inside')await p.mouse.move(145,40);
    else if(key==='inside-up')await p.mouse.up();
    else if(key==='release'||key==='outside-up')await p.mouse.up();
    else if(key==='clear'){if(!c.disabled)await p.mouse.click(c.rtl?43:257,40)}
    else if(key==='reset')await p.evaluate(()=>document.querySelector('form').reset());
    else if(key==='custom'||key==='clear-error')await p.evaluate(k=>document.querySelector('input').setCustomValidity(k==='custom'?'Rejected':''),key);
    else if(key==='range'||key==='all')await p.locator('input').evaluate((el,k)=>{
     if(k==='all')el.select();else el.setSelectionRange(1,3);
    },key);
    else if(key?.insert)await p.keyboard.insertText(key.insert);
    else if(key){
     // Allow Tabster to register the popup before traversing focus.
     if(key.endsWith('Tab'))await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
     await p.keyboard.press(key);
    }
    c.trace.push(await p.evaluate(()=>window.read()));
   }
  }
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const file=path.join(__dirname,'combo-form.slint');
 const Probe=slint.loadFile(file,{style:'fluent',quiet:true}).Probe;
 const errors=[];
 let checks=0;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const [i,c] of cases.entries()){
   const ui=new Probe({button:c.button,free:!!c.free,locked:!!c.locked,shortest:c.min??-1,longest:c.max??-1,rule:c.pattern??"",multi:c.multi,reverse:c.rtl,disabled:c.disabled}),log=[];
   const editing=require('../host/editing.cjs');
   ui.RTextEditing.pattern_mismatch=editing.patternMismatch;
   ui.RTextEditing.utf16_length=editing.utf16Length;
   ui.RTextEditing.emoji_backspace=editing.emojiBackspace;
   ui.RTextEditing.limit_edit=editing.limitEdit;
   ui.record=v=>log.push(v);
   ui.edit=(kind,s)=>log.push([kind,s]);
   const send=e=>ui.window.dispatchEvent(e);
   send({type:'window-active-changed',active:true});ui.activate();
   let optionPosition;
   for(const [j,key] of c.steps.entries()){
    if(key?.row!=null){
     optionPosition={x:150,y:78+34*key.row};
     send({type:'pointer-moved',position:optionPosition});
    }else if(key==='option-down'||key==='option-up'){
     send({type:key==='option-down'?'pointer-pressed':'pointer-released',position:optionPosition,button:'left'});
    }else if(key==='inside'||key==='back'||key==='inside-up'){
     send({type:key==='inside-up'?'pointer-released':'pointer-moved',position:{x:key==='back'?(c.rtl?43:257):145,y:40},button:'left'});
    }else if(['press','release','away','outside-up'].includes(key)){
     const position={x:key==='away'||key==='outside-up'?290:c.rtl?43:257,y:40};
     if(key==='press'||key==='away')send({type:'pointer-moved',position});
     if(key!=='away')send({type:key==='press'?'pointer-pressed':'pointer-released',position,button:'left'});
    }else if(key==='clear'){
     if(!c.disabled)for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:c.rtl?43:257,y:40},button:'left'});
    }else if(key==='reset')ui.reset();
    else if(key==='custom'||key==='clear-error')ui.message=key==='custom'?'Rejected':'';
    else if(key==='range')ui.select(3,7);
    else if(key==='all')ui.select(0,Buffer.byteLength(ui.data));
    else if(key?.insert){
     ui.RTextEditing.committing_text=true;
     try{
      for(const type of ['key-pressed','key-released'])send({type,text:key.insert});
     }finally{ui.RTextEditing.committing_text=false}
    }
    else if(key){
      const alt=key.startsWith('Alt+'), k=alt?key.slice(4):key;
      if(alt)send({type:'key-pressed',text:ui.alt});
      for(const type of ['key-pressed','key-released'])send({type,text:({'Shift+Tab':ui.backtab,ArrowDown:ui.down,ArrowUp:ui.up,Enter:ui.enter,Escape:ui.escape})[k]||ui["k"+k]||k});
      if(alt)send({type:'key-released',text:ui.alt});
    }
    await new Promise(resolve=>setTimeout(resolve,5));
    const row=[ui.expanded,ui.text,ui.missing,ui.include?[[ui.field,ui.data]]:[],log.slice()];
    row.push(ui.trigger,ui.clearing,ui.expander,ui.validates,ui.short_text,ui.mismatch,ui.custom_error,ui.check(),ui.failures,ui.submissions,c.range?[ui.start,ui.end]:null,ui.ring,ui.active);
    checks++;
    try{assert.deepEqual(row,c.trace[j])}catch{errors.push([i,j,key,row,c.trace[j]])}
   }
  }
 }finally{slint.quitEventLoop()}
 console.log(checks,'snapshots',errors.length,'differences');
 if(errors.length)console.log(JSON.stringify(errors.map(([i,j,k,a,b])=>[i,j,k,a.at(-2),b.at(-2),a.findIndex((v,n)=>JSON.stringify(v)!==JSON.stringify(b[n]))]).slice(0,35)));
 const first=new Map();for(const e of errors)if(!first.has(e[0]))first.set(e[0],e);
 assert.equal(errors.length,0,JSON.stringify([...first.values()].slice(0,8)));
}
capture().then(native).then(()=>{
 if(process.argv.includes('--native'))require('./compiled-form.cjs')('combo-form',cases);
}).catch(e=>{console.error(e);process.exitCode=1});
