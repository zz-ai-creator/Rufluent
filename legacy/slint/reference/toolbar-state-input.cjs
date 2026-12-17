const path=require('node:path'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/toolbar-stack');
const c=utf8.json(path.join(dir,'states.json'))[Number(process.argv[2])];
const file=path.resolve(__dirname,'../gallery/only-toolbar-radio.slint');
const source=utf8.read(file).replace('inherits Window {','inherits Window {entry := FocusScope { focus-on-tab-navigation:false; focus-on-click:false; } public function reset-start(){entry.focus();} out property <int> focused-index: group.focused ? group.index : bar.focused ? bar.index + 3 : -1; out property <string> tab: Key.Tab;out property <string> next: rtl ? Key.LeftArrow : Key.RightArrow;').replace('    RToolbar {','    bar := RToolbar {');
const reduced=source.replaceAll('theme-index: root.scheme;', 'theme-index: root.scheme; reduced-motion: true;');
const Probe=slint.loadSource(reduced,file,{style:'fluent',quiet:true}).ToolbarRadioGallery;
const {scheme,rtl,scale}=c,ui=new Probe({scheme,rtl,scale});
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
 for(const {index,name} of c.states){
  if((await lines.next()).value!==name)throw Error('Expected '+name);
  const [,x,y,w,h]=c.boxes[index],position={x:(x+w/2),y:(y+h/2)};
  const pointer=type=>send({type,position,button:'left'});
  switch(name){
   case 'selected': send({type:'window-active-changed',active:true});send({type:'pointer-moved',position:{x:2,y:2}});ui.reset_start();key(ui.tab);break;
   case 'focus':key(ui.next);break;
   case 'command':key(ui.tab);break;
   case 'space':key(' ',true);break;
   case 'hover':send({type:'key-released',text:' '});pointer('pointer-moved');break;
   case 'pressed':pointer('pointer-pressed');break;
   case 'disabled':send({type:'pointer-released',position:last,button:'left'});pointer('pointer-moved');break;
  }
  last=position;
  await wait(60);
  const expected=name==='hover'?3:name==='disabled'?4:index;
  if(ui.focused_index!==expected)throw Error('Case '+c.id+' '+name+' focus '+ui.focused_index+' expected '+expected);
  console.log(name);
 }
 await lines.next();
}
let last;
const pump=setInterval(()=>{},10);
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{clearInterval(pump);ui.hide();slint.quitEventLoop();process.stdin.unref()});
