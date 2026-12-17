const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-accordion-provider.slint');
if(!process.argv[2]){
 for(let i=0;i<4;i++)require('child_process').execFileSync(process.execPath,[__filename,String(i)],{stdio:'inherit',windowsHide:true});
 process.exit(0);
}
const keys=['Return','Tab','Home','End','LeftArrow','RightArrow','UpArrow','DownArrow','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;'+keys)
 .replace('navigation: root.circular ? AccordionNavigation.circular : AccordionNavigation.none;', 'controlled:true; navigation:AccordionNavigation.linear;')
 .replace(/root.log \+= .*?;/,'root.log += self.items[i].value + (next ? "+" : "-");');
const ui=new (slint.loadSource(source,file,{style:'fluent'}).AccordionGallery)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
async function click(x,y){
 const position={x,y};
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position,button:'left'}); await wait(12);
 }
}
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(10)}
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 for(const step of c.steps){
  await key(ui['k'+step.key.replace(/^Arrow(.+)$/,'$1Arrow').replace('Enter','Return')]);await wait(35);
  assert.equal(ui.trace,['Accordion',step.focus,step.requests,step.open].join('/'),step.key);
 }
 console.log('Controlled linear steps passed',c.multiple,c.collapsible);
}
const c=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/accordion/controlled.json'))[+process.argv[2]];
ui.multiple=c.multiple;ui.collapsible=c.collapsible;
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
