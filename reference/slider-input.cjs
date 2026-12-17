const path=require('node:path'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
const {dir,scale}=require('./slider-scale.cjs');
process.env.SLINT_SCALE_FACTOR=String(scale);
const slint=require('slint-ui');
const c=utf8.json(path.join(dir,'tests.json'))[Number(process.argv[2])];
const file=path.resolve(__dirname,'../gallery/only-slider.slint');
if((c.scale??1)!==scale)throw Error('Slider scale mismatch');
const keys={Tab:'Tab',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',ArrowUp:'UpArrow',ArrowDown:'DownArrow',Home:'Home',End:'End',PageUp:'PageUp',PageDown:'PageDown'};
const source=utf8.read(file).replace('inherits Window {',`inherits Window {
 entry := FocusScope {focus-on-tab-navigation:false; focus-on-click:false;}
 public function reset-start(){entry.focus();}
 out property <int> count;
 out property <int> commits;
 out property <int> cancels;
 in property <bool> disable-first;
 out property <int> current: -1;
 in-out property <[float]> states;
`+Object.entries(keys).map(([k,v])=>'out property <string> k'+k+': Key.'+v+';').join(' ')).replace('enabled: idx < 6;', 'enabled: idx < 6 && !(n == 0 && root.disable-first);').replace('value: [0,100,40,65,37,-0.25,50,80][idx];',`
 controlled: true; value: root.states[n];
 changed(v) => {root.states[n]=v;root.count+=1;}
 released(v) => {root.commits+=1;}
 canceled => {root.cancels+=1;}
 changed focused => {if self.focused {root.current=n;} else if root.current==n {root.current=-1;}}
`);
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).SliderGallery;
const states=new slint.ArrayModel(Array.from({length:16},(_,i)=>[0,100,40,65,37,-0.25,50,80][i%8]));
const ui=new Probe({scheme:c.scheme,rtl:c.rtl,states});
const send=e=>ui.window.dispatchEvent(e);
const key=(text,held=false)=>{
 send({type:'key-pressed',text});
 if(!held)send({type:'key-released',text});
};
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const lines=utf8.lines(process.stdin);
async function run(){
 ui.show();
 await wait(160);
 console.log('ready');
 let i=0,commits=0;
 const assert=require('node:assert/strict');
 for(const [name,end] of Object.entries({base:0,focus0:1,focus9:78,press4:150,press11:178,final:196})){
  if((await lines.next()).value!==name)throw Error('Expected '+name);
  send({type:'window-active-changed',active:true});
  if(!end){send({type:'pointer-moved',position:{x:1,y:1}});ui.reset_start()}
  // A capture can reactivate the native window between the base and first Tab.
  if(name==='focus0')ui.reset_start();
  for(;i<end;i++){
   const {action,values,count,focus}=c.steps[i];
   if(action==='Tab')watchFocus=true;
   if(typeof action==='string')key(ui['k'+action]);
   else{
    const [op,x,y]=action;
    const pointer=type=>send({type,position:{x,y},button:'left'});
    pointer('pointer-moved');
    if(op==='click'||op==='down')pointer('pointer-pressed');
    if(op==='click'||op==='up')pointer('pointer-released');
   }
   if(typeof action==='string' && count!==c.steps[i-1]?.count && action!=='Tab')commits++;
   if(Array.isArray(action) && focus>=0 && ['click','up'].includes(action[0]))commits++;
   assert.equal(ui.commits,commits,'release count at '+i);
   const info='case '+c.id+' step '+i+' '+action;
   for(let n=0;n<16;n++)assert.equal(states.rowData(n),values[n],info+' slider '+n+' actual '+states.rowData(n)+' expected '+values[n]);
   assert.equal(ui.count,count,info+' change count');
   if(focus>=0&&action==='Tab'){await wait(20);assert.equal(ui.current,focus,info+' focus '+ui.current+' expected '+focus)}
  }
  if(i>132)watchFocus=false;
  if(name==='final')send({type:'pointer-moved',position:{x:1,y:1}});
  await wait(120);
  if(name.startsWith('focus'))assert.equal(ui.current,Number(name.slice(5)));
  console.log(name);
 }
 await lines.next();
 const position={x:140,y:24};
 send({type:'pointer-moved',position});
 send({type:'pointer-pressed',position,button:'left'});
 ui.disable_first=true;
 await wait(40);
 send({type:'pointer-released',position,button:'left'});
 assert.equal(ui.commits,commits);
 assert.equal(ui.cancels,1);
}
// Keep the test window logically active during keyboard dispatch even when
// another Windows application has the foreground. Never move system focus.
let watchFocus=false;
const pump=setInterval(()=>{
 if(watchFocus&&ui.current<0)send({type:'window-active-changed',active:true});
},5);
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{clearInterval(pump);ui.hide();slint.quitEventLoop();process.stdin.unref()});
