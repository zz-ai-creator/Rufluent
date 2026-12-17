const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=[],keys={ArrowUp:'UpArrow',ArrowDown:'DownArrow',PageUp:'PageUp',PageDown:'PageDown',Home:'Home',End:'End',Escape:'Escape',Enter:'Return',Backspace:'Backspace'};
for(const [initial,display] of [[0],[1.285],[null],[null,'未设置'],[3.5,'3.5 px'],[4,''],[-2,'夜航 😀']])
 for(const mode of ['active','controlled','disabled','readonly','anonymous','optional']){
  cases.push({initial,display,mode,field:mode==='anonymous'?'':'数值',disabled:mode==='disabled',locked:mode==='readonly',controlled:mode==='controlled',required:mode!=='optional'});
 }
for(const c of cases.slice())cases.push({...c,min:3,max:5});
for(const c of cases.slice(0,42))cases.push({...c,pattern:'-?[0-9]+([.][0-9]+)?'});
const steps=[null,'ArrowUp','ArrowDown','PageUp','PageDown','Home','End','fill:','Escape','fill:2.375px','reset','Enter','fill:bad','Escape','fill:-5','ArrowUp','fill:','Enter','fill:123px','Enter','ArrowDown','fill:1e-2','Enter','fill:bad','Enter','fill:0.005','Enter','ArrowDown','fill:2.5','PageUp','reset','fill:3','type:7','Backspace','Enter','fill:1','reset','fill:😀1','type:2','type:3','type:4','custom','reset','clear'];
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'spin-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   await page.evaluate(args=>window.mount(...args),[c,i]);
   c.trace=[];
   for(const key of steps){
    if(key?.startsWith('fill:')){
     if(!c.disabled&&!c.locked)await page.locator('input').fill(key.slice(5));
    }else if(key==='reset')await page.evaluate(()=>document.querySelector('form').reset());
    else if(key==='custom'||key==='clear')await page.evaluate(k=>document.querySelector('input').setCustomValidity(k==='custom'?'Rejected':''),key);
    else if(key?.startsWith('type:'))await page.keyboard.type(key.slice(5));
    else if(key)await page.keyboard.press(key);
    c.trace.push(await page.evaluate(()=>window.snapshot()));
   }
  }
 }finally{await browser.close()}
}
function verify(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const Probe=slint.loadSource(`
  export { RTextEditing } from "../base/inputs.slint";
  import { RSpinButton } from "../base/spin.slint";
  export component Probe inherits Window {
   width:240px; height:64px;
   ${Object.entries(keys).map(([k,v])=>'out property <string> k'+k+':Key.'+v+';').join(' ')}
   in property <float> initial;
   in property <bool> empty;
   in property <bool> supplied;
   in property <string> display;
   in property <string> field;
   in property <bool> disabled;
   in property <bool> locked;
   in property <bool> mandatory;
   in property <bool> controlled;
   out property <string> data:item.form-value;
   out property <string> name:item.name;
   out property <bool> include:item.submits-value;
   out property <bool> missing:item.value-missing;
   callback record(string,string);
   in property <string> rule;
   out property <bool> mismatch:item.pattern-mismatch;
   out property <int> submissions;
   in property <int> shortest;
   in property <int> longest;
   in-out property <string> message;
   out property <bool> validates:item.will-validate;
   out property <bool> short-text:item.too-short;
   out property <bool> custom-error:item.custom-error;
   out property <int> failures;
   public function check() -> bool {return item.check-validity();}
   public function reset(){item.reset-form();}
   callback number(float);
   public function activate(){if !root.disabled {item.focus();}}
   public function select(){item.select-all();}
   item := RSpinButton {
    name:root.field; enabled:!root.disabled; read-only:root.locked; required:root.mandatory;
    pattern:root.rule; min-length:root.shortest; max-length:root.longest;
    custom-validity <=> root.message;
    submit-requested=>{if self.check-validity() {root.submissions+=1;}}
    validation-failed=>{root.failures+=1;}
    minimum:-10; maximum:10; step:0.25; step-page:2;
    default-value:root.initial; default-empty:root.empty; controlled:root.controlled;
    input(s)=>{root.record("input",s);}
    input-changed(s)=>{root.record("change",s);}
    value-requested(v)=>{root.number(v);}
    display-requested(s)=>{root.record("display",s);}
    display-value:root.display; has-display-value:root.supplied;
   }
  }`,path.join(__dirname,'spin-probe.slint'),{style:'fluent',quiet:true}).Probe;
 const failures=[];
 let checks=0;
 for(const [i,c] of cases.entries()){
  const ui=new Probe({rule:c.pattern??'',shortest:c.min??-1,longest:c.max??-1,mandatory:c.required,initial:c.initial??0,empty:c.initial===null,display:c.display??'',supplied:c.display!==undefined,field:c.field,disabled:c.disabled,controlled:c.controlled,locked:c.locked});
  const editing=require('../host/editing.cjs');
  ui.RTextEditing.pattern_mismatch=editing.patternMismatch;
  ui.RTextEditing.utf16_length=editing.utf16Length;
  ui.RTextEditing.limit_edit=editing.limitEdit;
  const events=[];
  ui.record=(kind,text)=>events.push([kind,text]);
  ui.number=v=>events.push(["value",Math.fround(v)]);
  ui.window.dispatchEvent({type:'window-active-changed',active:true});ui.activate();
  function send(text){for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text})}
  for(const [n,key] of steps.entries()){
   if(key?.startsWith('fill:')){
    ui.select();send(key.slice(5)||ui.kBackspace);
   }else if(key?.startsWith('type:'))send(key.slice(5));
   else if(key==='reset')ui.reset();
   else if(key==='custom'||key==='clear')ui.message=key==='custom'?'Rejected':'';
   else if(key)send(ui['k'+key]);
   const actual=[ui.data,ui.missing,ui.include?[[ui.name,ui.data]]:[],events.splice(0),ui.validates,ui.short_text,ui.custom_error,ui.check(),ui.failures,ui.submissions,ui.mismatch];
   checks++;
   try{assert.deepEqual(actual,c.trace[n])}catch{failures.push([i,key,actual,c.trace[n]])}
  }
 }
 console.log(cases.length,'cases',checks,'snapshots',failures.length,'differences');
 const first=new Map();
 for(const f of failures)if(!first.has(f[0]))first.set(f[0],f);
 assert.equal(failures.length,0,JSON.stringify([...first.values()].slice(0,12)));
}
baseline().then(verify).catch(e=>{console.error(e);process.exitCode=1});
