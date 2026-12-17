const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-carousel.slint');
const src=vmUtf8.read(file).replace('inherits Window {',`inherits Window {
    out property <int> active: carousel.active-index;
    out property <int> count: carousel.page-count;
    out property <string> history: events;
    public function card(i:int) -> int { return carousel.select-card(i); }
    public function direction(prev:bool) -> int { return carousel.select-page-by-direction(prev); }
    public function choose(i:int) { carousel.select-page-by-index(i); }
`);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).CarouselExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const Standalone=slint.loadSource(`
 import { RCarouselProvider } from "../base/carousel.slint";
 export component Playback inherits Window {
    in property <bool> paused;
    in property <bool> controlled;
    out property <int> selected: player.active-index;
    out property <bool> playing: player.playing;
    in-out property <string> log;
    public function start() { player.enable-autoplay(true); }
    public function choose(i:int) { player.select-page-by-index(i); }
    player := RCarouselProvider {
        pages: 3; autoplay-interval: 50ms; suspended: root.paused; controlled: root.controlled;
        index-change(i,reason) => {
            root.log += reason+i;
            if reason == "autoplay" { self.enable-autoplay(false); }
        }
        playback-change(on) => { root.log += on ? "+" : "-"; }
    }
 }`,file,{style:'fluent',quiet:true}).Playback;
 const player=new Standalone({paused:true});
 player.choose(2);player.start();player.start();
 await wait(150);
 assert.equal(player.log,"click2+");
 player.paused=false;
 for(let i=0;i<40&&player.playing;i++)await wait(20);
 assert.equal(player.log,"click2+autoplay0-");
 assert.equal(player.selected,0);
 player.controlled=true;player.choose(1);
 assert.equal(player.selected,0);
 assert.equal(player.log,"click2+autoplay0-click1");
 const report=[];
 for(const c of vmUtf8.json(require('node:path').resolve(__dirname,'../.local/carousel-provider/tests.json'))){
  const ui=new Probe({rtl:c.rtl,circular:c.circular,exercise:true,extent:typeof c.cardWidth==='number'?c.cardWidth:0,play:false});
  if(Array.isArray(c.cardWidth))ui.widths=new slint.ArrayModel(c.cardWidth);
  await wait(55);
  for(const step of c.steps){
   const op=step.op;
   const result=typeof op==='number'?ui.choose(op):op.startsWith('card')?ui.card(+op.slice(4)):ui.direction(op==='prev');
   const actual={active:ui.active,count:ui.count,events:ui.history,result};
   assert.deepEqual(actual,{active:step.active,count:step.count,events:step.events,result:step.result??null},JSON.stringify([c.cardWidth,c.circular,c.rtl,op,actual,step]));
   report.push({rtl:c.rtl,circular:c.circular,cardWidth:c.cardWidth,op,...actual});
  }
 }
 assert.equal(report.length,156);
 fs.writeFileSync(path.resolve(__dirname,'../.local/carousel-provider/results.json'),JSON.stringify(report,null,2));
 console.log(report.length,'carousel transitions matched');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
