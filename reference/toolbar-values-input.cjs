const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-toolbar.slint');
const utf8=require('../tools/utf8.cjs');
const source=`
import { RToolbar,ToolItem } from "../base/toolbar.slint";
export component Probe inherits Window {
 width:8000px; height:100px;
 in property <bool> controlled;
 in property <bool> rtl;
 in-out property <[ToolItem]> items <=> bar.items;
 callback publish(string,[string]);
 bar := RToolbar {
   x:0px; y:0px; width:8000px; height:40px;
   controlled:root.controlled; rtl:root.rtl;
   checked-value-change(name,values) => { root.publish(name,values); }
 }
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const list=m=>Array.from({length:m.rowCount()},(_,i)=>m.rowData(i));
async function run(){
 const cases=utf8.json(path.resolve(__dirname,'../.local/toolbar/values.json'));
 let count=0;
 for(const burst of [false,true])for(const {rtl,controlled,padding,steps} of cases){
   const values='abclr';
   const items=Array.from(values,(value,i)=>({value,text:value,kind:i<3?'toggle':'radio',
     name:i<3?'style':'align',order:value==='a'?2:1,checked:'acl'.includes(value)}));
   for(let i=0;i<padding;i++)items.push({value:'x'+i,name:'extra',kind:'toggle',disabled:true,text:'x'});
   const ui=new Probe({controlled,rtl,items:new slint.ArrayModel(items)});
   const log=[];
   ui.publish=(name,model)=>log.push([name,model]);
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(80);
   for(const {v,changes,checked} of steps){
     const x=56+96*values.indexOf(v),position={x:rtl?8000-x:x,y:20};
     for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
       ui.window.dispatchEvent({type,position,button:'left'});
     if(burst && changes.length!==steps.length)continue;
     const deadline=Date.now()+2000;
     while(log.length<changes.length && Date.now()<deadline)await wait(12);
     const state=list(ui.items).filter(r=>r.checked).map(r=>r.value).join('');
     assert.deepEqual([log.map(([name,m])=>[name,list(m)]),state],[changes,checked],JSON.stringify({count,v,rtl,controlled,padding}));
     count+=burst?changes.length:1;
   }
 }
 assert.equal(count,312);
 console.log(count,'ordered toolbar changes passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
