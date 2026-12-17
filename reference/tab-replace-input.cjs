const utf8=require('../tools/utf8.cjs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../verify/tab-replace.slint');
const keys={Home:'Home',End:'End',ArrowUp:'UpArrow',Space:'Space',Tab:'Tab',Enter:'Return',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',ArrowDown:'DownArrow'};
const fields=Object.entries(keys).map(([name,key])=>'out property<string> k'+name+':Key.'+key+';').join(' ');
const source=utf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const {TabReplace}=slint.loadSource(source,file,{style:'fluent'});
const tests=JSON.parse(utf8.read(path.resolve(__dirname,'../.local/tab-replace/tests.json')));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 assert.equal(tests.length,16);
 let count=0;
 for(const immediate of [true,false])for(const inplace of [false,true])for(const c of tests){
   assert.equal(c.steps.length,41);
   const ui=new TabReplace();
   ui.auto_select=c.auto;ui.controlled=c.controlled;ui.rtl=c.rtl;ui.vertical=c.vertical;
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   const model=new slint.ArrayModel([]);
   if(inplace)ui.records=model;
   let rows=[],burstEnd=-1;
   for(const [index,s] of c.steps.entries()){
     if(typeof s.op==='string'){
       const [method,key]=s.op.includes(':')?s.op.split(':'):['press',s.op];
       const text=ui['k'+key];
       const types=method==='down'?['key-pressed']:method==='up'?['key-released']:['key-pressed','key-released'];
       for(const type of types)ui.window.dispatchEvent({type,text});
     }else{
       rows=Array.from(s.op.order,value=>({value,label:value,disabled:value===s.op.disabled}));
       if(!inplace)ui.records=rows;
       else {
         const old=model.rowCount();
         if(old>rows.length){
           const removed=Array.from({length:old},(_,i)=>model.rowData(i)).findIndex(o=>!rows.some(r=>r.value===o.value));
           model.remove(removed,old-rows.length);
         }
         for(const [i,row] of rows.entries()){
           if(i>=model.rowCount())model.push(row);
           else {
             const prev=model.rowData(i);
             if(prev.value!==row.value||prev.disabled!==row.disabled)model.setRowData(i,row);
           }
         }
         assert.equal(model.rowCount(),rows.length);
       }
     }
     if(immediate && s.op.burst)burstEnd=index+s.op.burst;
     if(index<burstEnd)continue;
     // Deliver Enter or Space in the same event-loop turn as the model mutation.
     if(immediate && typeof s.op!=="string" && ["Enter","Space"].includes(c.steps[index+1]?.op))continue;
     await wait(index===burstEnd?180:45);
     const selected=rows.find(r=>r.value===ui.value&&!r.disabled)?.value??'';
     assert.deepEqual([ui.cursor,selected,ui.events],[s.focus,s.selected,s.events],JSON.stringify([count,immediate,inplace,s.op]));
     count++;
   }
 }
 assert.equal(count,2144);
 console.log(count,'tab replacement steps passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
