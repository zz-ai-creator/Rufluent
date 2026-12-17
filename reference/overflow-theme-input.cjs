const path=require('node:path'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/overflow-themes');
const c=utf8.json(path.join(dir,'tests.json'))[Number(process.argv[2])];
const file=path.resolve(__dirname,'../gallery/only-overflow-long.slint');
process.env.SLINT_SCALE_FACTOR='1';
const source=utf8.read(file).replace('inherits Window {',`inherits Window {
 out property <string> status: root.title;
 out property <string> down: Key.DownArrow;
 out property <string> up: Key.UpArrow;
 out property <string> end: Key.End;
 out property <string> home: Key.Home;
 out property <string> escape: Key.Escape;
 out property <string> enter: Key.Return;
`);
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).LongOverflowGallery;
const ui=new Probe({scheme:c.scheme});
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
 const assert=require('node:assert/strict');
 const more=32+c.base.at(-1)[1];
 const move=(x,y)=>send({type:'pointer-moved',position:{x,y}});
 const click=(x,y)=>{
  move(x,y);
  for(const type of ['pointer-pressed','pointer-released'])send({type,position:{x,y},button:'left'});
  move(540,240);
 };
 const check=(cursor,picked='',count=c.rows.length)=>assert.equal(ui.status,'Long/'+count+'/'+cursor+'/'+picked);
 const last=c.rows.length-1;
 const [x,y,w,h]=c.menuBoxes.at(-2),position={x:x+w/2,y:y+h/2};
 for(const name of ['base','end','return','home','wheel','wide']){
  if((await lines.next()).value!==name)throw Error('Expected '+name);
  switch(name){
   case 'base':
    send({type:'window-active-changed',active:true});move(540,240);check(-1);break;
   case 'end':
    click(more,36);await wait(45);check(0);key(ui.end);check(last);break;
   case 'return':
    key(ui.enter);await wait(50);check(-1,c.picked);break;
   case 'home':
    click(more,36);await wait(45);key(ui.home);check(0,c.picked);break;
   case 'wheel':
    move(position.x,position.y);
    send({type:'pointer-scrolled',position,deltaX:0,deltaY:-900});
    await wait(450);move(540,240);break;
   case 'wide':
    click(position.x,position.y);await wait(60);check(-1,c.rows.at(-2));
    click(220,274);await wait(70);check(0,c.rows.at(-2));
    await wait(350);check(-1,c.rows.at(-2),c.rows.length+c.base.length-c.wide.length);break;
  }
  await wait(220);
  console.log(name);
 }
 await lines.next();
 click(72,276);await wait(80);
 click(more,36);await wait(60);
 key(ui.up);check(last,c.rows.at(-2));
 key(ui.down);check(0,c.rows.at(-2));
 key(ui.escape);await wait(60);check(-1,c.rows.at(-2));
}
const pump=setInterval(()=>{},10);
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{clearInterval(pump);ui.hide();slint.quitEventLoop();process.stdin.unref()});
