const path=require('node:path'),utf8=require('../tools/utf8.cjs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-checkbox.slint');
const source=utf8.read(file).replace('inherits Window {',`inherits Window {
    out property <string> enter: Key.Return;
    in-out property <[int]> states;
    out property <int> count;
`).replace('checked: mod(j,3) == 1; mixed: mod(j,3) == 2;',`controlled:true; checked: root.states[6*i+j]==1; mixed: root.states[6*i+j]==2;
    change(value) => {root.states[6*i+j]=value?1:0;root.count+=1;}`);
const Probe=slint.loadSource(source,file,{quiet:true,style:'fluent'}).CheckboxGallery;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 let total=0;
 for(const c of utf8.json(path.join(__dirname,'../.local/checkbox/tests.json'))){
  const states=new slint.ArrayModel(Array.from({length:48},(_,i)=>i%3));
  const ui=new Probe({scheme:c.scheme,rtl:c.rtl,states});
  const send=e=>ui.window.dispatchEvent(e);
  const click=([x,y])=>{
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x,y},button:'left'});
  };
  const key=text=>{for(const type of ['key-pressed','key-released'])send({type,text})};
  await wait(65);
  try{
   send({type:'window-active-changed',active:true});
   let prev='012'.repeat(16),count=0;
   assert.equal(c.steps.length,144);
   for(const {action,state} of c.steps){
    if(typeof action==='string')key(action==='Space'?' ':ui.enter);
    else click(action);
    if(prev!==state)count++;
    const actual=Array.from({length:48},(_,i)=>Number(states.rowData(i))).join('');
    assert.equal(actual,state,'case '+c.id+' step '+total+' '+action+' '+actual+' expected '+state);
    assert.equal(ui.count,count);
    prev=state;total++;
   }
   states.setRowData(0,1);await wait(30);
   const [x,y,w,h]=c.boxes[0][0];click([x+w/2,y+h/2]);
   assert.equal(states.rowData(0),0);
  }finally{ui.hide()}
 }
 console.log(total,'checkbox actions verified');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
