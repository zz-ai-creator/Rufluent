const path=require('node:path'),utf8=require('../tools/utf8.cjs');
const [percent,kind]=process.argv.slice(2);
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR=String(Number(percent)/100);
const slint=require('slint-ui');
const gallery=slint.loadFile(path.join(__dirname,'../gallery/only-'+kind+'.slint'),{style:'fluent',quiet:true});
const Probe=gallery[{'checkbox':'CheckboxGallery','switch':'SwitchGallery','toggle-wrap':'ToggleWrap'}[kind]];
const ui=new Probe(kind==='switch'?{reduced:true}:{});
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const lines=utf8.lines(process.stdin);
const pump=setInterval(()=>{},10);
slint.runEventLoop({quitOnLastWindowClosed:false});
async function run(){
 ui.show();await wait(160);console.log('ready');
 for await(const line of lines){
  const [id,scheme,rtl]=line.split(',');
  ui.scheme=Number(scheme);ui.rtl=rtl==='1';
  ui.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
  await wait(85);
  console.log(id);
 }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{clearInterval(pump);ui.hide();slint.quitEventLoop();process.stdin.unref()});
