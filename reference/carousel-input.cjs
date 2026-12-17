const path=require('node:path'),assert=require('node:assert/strict'),utf8=require('../tools/utf8.cjs'),fs=require('node:fs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/carousel-themes');
const file=path.resolve(__dirname,'../gallery/only-carousel.slint');
const keys={Tab:'Tab',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',End:'End',Home:'Home',Enter:'Return',Shift:'Shift'};
const source=utf8.read(file).replace('inherits Window {','inherits Window {out property <string> status: root.title;'+Object.entries(keys).map(([k,v])=>'out property <string> k'+k+': Key.'+v+';').join('\n')).replace('carousel := RCarousel {','carousel := RCarousel { reduced-motion: true;');
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).CarouselExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const cases=utf8.json(path.join(dir,'tests.json')),report=[];
 assert.equal(new Set(cases.map(c=>[c.scheme,c.rtl,c.wide,c.overlay,c.images,c.expanded].join())).size,108);
 const quick=process.argv.includes('--quick');
 for(const c of cases){
  if(quick&&c.id>=12&&c.id<96)continue;
  const {scheme,rtl,wide,overlay,images,expanded,circular,brand,play}=c;
  const ui=new Probe({scheme,rtl,wide,overlay,images,expanded,circular,brand,play,testing:true});
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  send({type:'pointer-moved',position:{x:1,y:1}});
  await wait(40);
  const buttons=c.boxes.filter(b=>b[0].includes('Button'));
  for(const [i,{op,state}] of c.steps.entries()){
   if(typeof op==='number'){
    const [,x,y,w,h]=buttons.at(op);
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:x+w/2,y:y+h/2},button:'left'});
   }else{
    const seq=op.split('+').map(k=>k==='Space'?' ':ui['k'+k]);
    for(const text of seq)send({type:'key-pressed',text});
    for(const text of seq.reverse())send({type:'key-released',text});
   }
   await wait(22);
   report.push({id:c.id,i,op,actual:ui.status,expected:'Carousel/'+state.join('/')});
  }
 }
 fs.writeFileSync(path.join(dir,quick?'quick.json':'input.json'),JSON.stringify(report,null,2),'utf8');
 const errors=report.filter(r=>r.expected!==r.actual);
 console.log(report.length,'steps',errors.length,'errors',errors.slice(0,2));
 assert.equal(report.length,quick?352:1584);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
