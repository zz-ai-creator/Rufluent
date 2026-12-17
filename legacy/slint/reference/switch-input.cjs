const path=require('node:path'),utf8=require('../tools/utf8.cjs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-switch.slint');
const source=utf8.read(file).replace('inherits Window {',`inherits Window {
    out property <string> enter: Key.Return;
    in-out property <[bool]> states;
    out property <int> count;
`).replace('checked: mod(j,2) == 1;',`controlled:true; checked: root.states[4*i+j];
    change(value) => {root.states[4*i+j]=value;root.count+=1;}`);
const Probe=slint.loadSource(source,file,{quiet:true,style:'fluent'}).SwitchGallery;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 let total=0;
 for(const c of utf8.json(path.join(__dirname,'../.local/switch/tests.json'))){
  const states=new slint.ArrayModel(Array.from({length:24},(_,i)=>i%2===1));
  const ui=new Probe({scheme:c.scheme,rtl:c.rtl,wide:c.wide,reduced:true,states});
  const send=e=>ui.window.dispatchEvent(e);
  const click=([x,y])=>{
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x,y},button:'left'});
  };
  const key=text=>{for(const type of ['key-pressed','key-released'])send({type,text})};
  await wait(65);
  try{
   send({type:'window-active-changed',active:true});
   let prev='01'.repeat(12),count=0;
   assert.equal(c.steps.length,72);
   for(const {action,state} of c.steps){
    if(typeof action==='string')key(action==='Space'?' ':ui.enter);
    else click(action);
    if(prev!==state)count++;
    const actual=Array.from({length:24},(_,i)=>Number(states.rowData(i))).join('');
    assert.equal(actual,state,'case '+c.id+' step '+total+' '+action+' '+actual+' expected '+state);
    assert.equal(ui.count,count);
    prev=state;total++;
   }
   states.setRowData(0,true);await wait(30);
   const [x,y,w,h]=c.boxes[0][0];click([x+w/2,y+h/2]);
   assert.equal(states.rowData(0),false);
  }finally{ui.hide()}
 }
 console.log(total,'switch actions verified');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
