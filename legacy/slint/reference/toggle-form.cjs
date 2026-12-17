const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=[];
for(const kind of ['checkbox','switch'])
 for(const initial of kind==='checkbox'?[false,true,'mixed']:[false,true])
 for(const required of [false,true])
 for(const state of kind==='checkbox'?['active','disabled']:['active','disabled','focusable'])
 for(const [name,value] of [['','skip'],['choice',undefined],['choice',''],['选项','夜航 😀']])
  cases.push({kind,initial,required,name,value,enabled:state==='active',focusable:state==='focusable'});
async function reference(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toggle-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  return await p.evaluate(c=>window.trace(c),cases);
 }finally{await browser.close()}
}
function verify(expected){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const types={};
 for(const kind of ['checkbox','switch']){
  const tag=kind==='checkbox'?'RCheckBox':'RSwitch';
  types[kind]=slint.loadSource(`
   import { ${tag} } from "../base/${kind}.slint";
   export component FormProbe inherits Window {
    width: 100px; height: 48px;
    in property <bool> initial;
    in property <bool> partial;
    in property <bool> available;
    in property <bool> focusable;
    in property <bool> mandatory;
    in property <string> field;
    in property <string> payload: "on";
    out property <bool> selected: item.checked;
    out property <bool> mixed: ${kind==='checkbox'?'item.mixed':'false'};
    out property <bool> missing: item.value-missing;
    out property <bool> include: item.submits-value;
    out property <string> key: item.name;
    out property <string> data: item.value;
    item := ${tag} {
     x: 0px; y: 0px; default-checked: root.initial;
     ${kind==='checkbox'?'default-mixed: root.partial;':'disabled-focusable: root.focusable; reduced-motion: true;'}
     name: root.field; value: root.payload; enabled: root.available; required: root.mandatory;
    }
   }`,path.join(__dirname,'form-probe.slint'),{style:'fluent',quiet:true}).FormProbe;
 }
 cases.forEach((c,i)=>{
  const props={initial:c.initial===true,partial:c.initial==='mixed',available:c.enabled,focusable:c.focusable,mandatory:c.required,field:c.name};
  if(c.value!==undefined)props.payload=c.value;
  const ui=new types[c.kind](props);
  const read=()=>[ui.selected,ui.mixed,ui.missing,ui.include?[[ui.key,ui.data]]:[]];
  const result=[read()];
  for(let j=0;j<2;j++){
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
    ui.window.dispatchEvent({type,position:{x:16,y:16},button:'left'});
   result.push(read());
  }
  assert.deepEqual(result,expected[i],JSON.stringify({c,result,reference:expected[i]}));
 });
 console.log(cases.length,'form cases verified,',cases.length*3,'snapshots');
}
reference().then(verify).catch(err=>{console.error(err);process.exitCode=1});
