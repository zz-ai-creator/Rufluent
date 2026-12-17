const path=require('node:path'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const kind=process.argv[2],slint=require('slint-ui');
const c=utf8.json(path.join(__dirname,'../.local/'+kind+'-states/tests.json'))[Number(process.argv[3])];
const file=path.resolve(__dirname,'../gallery/only-'+kind+'.slint');
const source=utf8.read(file).replace('inherits Window {','inherits Window {entry := FocusScope {focus-on-tab-navigation:false; focus-on-click:false;} public function reset-start(){entry.focus();} out property <string> tab:Key.Tab; out property <int> current: -1;').replace('theme-index: root.scheme;', 'changed focused => { if self.focused { root.current = i*10+j; } else if root.current == i*10+j { root.current=-1; } } theme-index: root.scheme;');
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true})[kind==='checkbox'?'CheckboxGallery':'SwitchGallery'];
const ui=new Probe({scheme:c.scheme,rtl:c.rtl});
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
 for(const {name,index} of c.frames){
  if((await lines.next()).value!==name)throw Error('Expected '+name);
  if(name==='focus0'){
 send({type:'window-active-changed',active:true});
 send({type:'pointer-moved',position:{x:1,y:1}});
 ui.reset_start();
  }
  const [x,y,w,h]=c.boxes[index][0];
  const pointer=type=>send({type,position:{x:x+w/2,y:y+h/2},button:'left'});
  if(name.startsWith('focus')){
   send({type:'window-active-changed',active:true});
   key(ui.tab);
  }
  if(name.startsWith('hover'))pointer('pointer-moved');
  if(name.startsWith('press'))pointer('pointer-pressed');
  if(name.startsWith('click'))pointer('pointer-released');
  await wait(name==='focus0'?200:kind==='checkbox'?100:260);
  if(name.startsWith('focus')){
   console.log('focus='+ui.current);
   if(ui.current!==index)throw Error('Tab focus '+ui.current+' expected '+index);
  }
  console.log(name);
 }
 await lines.next();
}
const pump=setInterval(()=>{},10);
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{clearInterval(pump);ui.hide();slint.quitEventLoop();process.stdin.unref()});
