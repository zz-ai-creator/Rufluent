const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'listbox-provider.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const keys={Shift:'Shift',Control:'Control',Alt:'Alt',Escape:'Escape',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',Tab:'Tab','Shift+Tab':'Backtab',ArrowUp:'UpArrow',ArrowDown:'DownArrow',Home:'Home',End:'End',Space:'Space',Enter:'Return',PageUp:'PageUp',PageDown:'PageDown'};
async function main(){
 const Probe=slint.loadFile(path.join(__dirname,'listbox-focus.slint'),{style:'fluent',quiet:true}).Probe;
 const browser=await chromium.launch({channel:'chrome'});
 const errors=[],cases=[];
 let id=0,total=0;
 try{
 for(const controlled of [false,true])for(const manual of [false,true])for(const multi of [false,true])for(const rtl of [false,true])for(const first of ['ArrowUp','ArrowDown','Enter',3]){
  const p=await browser.newPage();
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  const config={manual,multi,rtl,controlled};
  await p.evaluate(cfg=>show(cfg),{...config,id:++id,scheme:0,grouped:false});
  await p.waitForSelector('.fui-Listbox');
  const steps=[],trace=[];
  cases.push({...config,steps,trace});
  const ui=new Probe(config),events=[];
  ui.record=v=>events.push(v);
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  for(const key of [null,'Tab',first,'Enter','Home','ArrowDown','Space','End','ArrowDown','PageUp','PageDown',3,'Shift',3,'Control',3,'Alt',3,'Enter',3,'Space',1,'Escape',0,'r',3,'ArrowLeft',3,'ArrowRight',0,'ArrowDown','ArrowDown','Space','Tab','Shift+Tab']){
   if(typeof key==='number'){
    const box=await p.locator('.fui-Option').nth(key).boundingBox();
    const position={x:100,y:box.y+box.height/2};
    steps.push(position);
    await p.mouse.click(position.x,position.y);
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position,button:'left'});
   }else if(key){
    steps.push(keys[key]?ui["k"+keys[key]]:key);
    await p.keyboard.press(key);
    for(const type of ['key-pressed','key-released'])send({type,text:keys[key]?ui['k'+keys[key]]:key});
   }else steps.push(null);
   await new Promise(done=>setTimeout(done,10));
   const expected=await p.evaluate(()=>{
    const box=document.querySelector('.fui-Listbox'),rows=[...document.querySelectorAll('.fui-Option')];
    return [rows.findIndex(r=>r.id===box.getAttribute('aria-activedescendant')),document.activeElement===box,
      rows.findIndex(r=>r.hasAttribute('data-activedescendant-focusvisible')),
      rows.map(r=>+(r.getAttribute('aria-selected')==='true'||r.getAttribute('aria-checked')==='true')).join(''),window.changes.join('-')];
   });
   trace.push(expected);
   const actual=[ui.active,ui.focused,ui.ring,ui.state,events.join('-')];
   total++;
   if(JSON.stringify(actual)!==JSON.stringify(expected))errors.push([id,key,actual,expected]);
  }
  await p.close();
 }
 }finally{await browser.close()}
 console.log(total,'snapshots',errors.length,'differences',JSON.stringify(errors.slice(0,8)));
 assert.equal(total,2240);
 assert.equal(errors.length,0);
 if(process.argv.includes('--native'))require('./compiled-form.cjs')('listbox-focus',cases);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
main().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
