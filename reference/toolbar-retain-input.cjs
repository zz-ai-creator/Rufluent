const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-toolbar.slint');
const utf8=require('../tools/utf8.cjs');
const source=`
import { RToolbar,ToolItem,ToolCheckedValue } from "../base/toolbar.slint";
export component Probe inherits Window {
 width:800px; height:100px;
 in property <bool> controlled;
 in property <bool> rtl;
 in-out property <[ToolItem]> items <=> bar.items;
 in property <bool> replace;
 in-out property <[ToolCheckedValue]> records <=> bar.checked-values;
 out property <bool> busy: bar.values-busy;
 public function refresh() { bar.refresh-checked-values(); }
 pure public function selected(i:int) -> bool { return bar.is-checked(i); }
 callback publish(string,[string]);
 out property <string> selection: (bar.is-checked(0) ? "a" : "") + (bar.is-checked(1) ? "b" : "") + (bar.is-checked(2) ? "c" : "");
 callback observed(string);
 changed selection => { observed(selection); }
 bar := RToolbar {
   x:0px; y:0px; width:800px; height:40px;
   use-checked-values:true;
   default-checked-values:root.replace ? [{name:"style",value:"b"},{name:"align",value:"r"}] : [{name:"style",value:"x"},{name:"style",value:"c"},{name:"style",value:"a"},{name:"align",value:"l"}];
   controlled:root.controlled; rtl:root.rtl;
   checked-value-change(name,values) => { root.publish(name,values); }
 }
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const list=m=>Array.from({length:m.rowCount()},(_,i)=>m.rowData(i));
async function atomic(){
 const row=value=>({name:'style',value});
 const records=key=>[row('a'),...Array.from({length:512},(_,i)=>row('hidden'+i)),row(key)];
 for(const inplace of [false,true]){
   const ui=new Probe({controlled:true});
   const changes=[];
   ui.observed=value=>changes.push(value);
   ui.items=Array.from('abc',value=>({...row(value),text:value,kind:'toggle'}));
   const model=new slint.ArrayModel(records('b'));
   ui.records=model;
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   const settle=async expected=>{
     const end=Date.now()+2500;
     do{
       await wait(5);
       if(changes.length && !ui.busy && ui.selection===expected)break;
     }while(Date.now()<end);
     await wait(25);
     assert.equal(ui.selection,expected,JSON.stringify({inplace,changes,busy:ui.busy}));
     assert.equal(ui.busy,false);
   };
   await settle('ab');
   model.setRowData(model.rowCount()-1,row('c'));
   ui.refresh();
   await settle('ac');
   model.setRowData(model.rowCount()-1,row('b'));
   ui.refresh();
   await settle('ab');
   ui.window.dispatchEvent({type:'pointer-moved',position:{x:2,y:2}});
   for(const key of 'cbc'){
     const before=ui.selection;
     changes.length=0;
     if(inplace)model.setRowData(model.rowCount()-1,row(key));
     else ui.records=records(key);
     changes.push(ui.selection);
     await settle('a'+key);
     assert.ok(changes.every(s=>s===before||s==='a'+key),JSON.stringify({inplace,changes}));
   }
   changes.length=0;
   if(inplace)model.setRowData(model.rowCount()-1,row('b'));
   else ui.records=records('b');
   const deadline=Date.now()+1000;
   while(!ui.busy && Date.now()<deadline)await wait(1);
   assert.ok(ui.busy,'expected a pending rebuild');
   if(inplace){
     model.setRowData(0,row('other'));
     model.setRowData(model.rowCount()-1,row('c'));
   }else{
     const replacement=records('c');
     replacement[0]=row('other');
     ui.records=replacement;
   }
   await settle('c');
   assert.ok(changes.every(s=>s==='c'||s==='ac'),JSON.stringify({inplace,changes}));
 }
 console.log('8 mounted and 4 pre-layout model transitions passed');
}
async function run(){
 await atomic();
 const cases=utf8.json(path.resolve(__dirname,'../.local/toolbar/retain.json'));
 let count=0;
 for(const {rtl,controlled,steps} of cases){
   const ui=new Probe({controlled,rtl});
   const log=[];
   ui.publish=(name,model)=>log.push([name,model]);
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   let order;
   for(const {op,changes,checked} of steps){
     if(op.startsWith('=')){
       order=op.slice(1);
       ui.items=Array.from(order,value=>({value,text:value,kind:'lr'.includes(value)?'radio':'toggle',name:'lr'.includes(value)?'align':'style'}));
     }else if(op==='?'){
       if(!controlled)ui.replace=true;
     }else if(op==='!'){
       if(controlled)ui.records=[...Array.from({length:80},(_,i)=>'hidden'+i),'b','x','r'].map(value=>({name:value==='r'?'align':'style',value}));
     }else{
       const x=56+96*order.indexOf(op),position={x:rtl?800-x:x,y:20};
       for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
         ui.window.dispatchEvent({type,position,button:'left'});
     }
     await wait(45);
     const deadline=Date.now()+1500;
     while(ui.busy && Date.now()<deadline)await wait(10);
     const state=[...order].filter((_,i)=>ui.selected(i)).join('');
     assert.deepEqual([log.map(([name,m])=>[name,list(m)]),state,ui.busy],[changes,checked,false],JSON.stringify({count,op,rtl,controlled}));
     count++;
   }
 }
 assert.equal(count,72);
 console.log(count,'toolbar retention steps passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
