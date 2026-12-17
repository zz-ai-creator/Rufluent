const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright-core'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const dir=path.resolve(__dirname,'../.local/carousel-playback');
fs.mkdirSync(dir,{recursive:true});
const file=path.resolve(__dirname,'../base/carousel.slint');
// Expose the actual nested button for observation without adding test API to the library.
const source=utf8.read(file).replace('play := RCarouselAutoplayButton {',`
    out property <bool> observed: play.checked;
    out property <bool> pause-icon: play.icon == @image-url("../icons/fluent/PauseCircle20Regular.svg");
    play := RCarouselAutoplayButton {`).replace('nav := RCarouselNavContainer {',`
    out property <bool> observed: nav.observed;
    out property <bool> pause-icon: nav.pause-icon;
    nav := RCarouselNavContainer {`)+`
export component PlaybackProbe inherits Window {
    width: 400px; height: 220px;
    in property <bool> managed;
    in property <bool> initial;
    in property <bool> confirmed;
    in property <bool> rtl;
    out property <bool> checked: carousel.observed;
    out property <bool> pause-icon: carousel.pause-icon;
    out property <bool> playing: carousel.playing;
    out property <int> page: carousel.active-index;
    out property <string> events;
    function log(e:string) { events += (events == "" ? "" : "-") + e; }
    carousel := RCarousel {
        x: 20px; y: 20px; width: 360px; height: 112px + self.inline-space;
        playback: true; wide: true; circular: true; rtl: root.rtl;
        playback-controlled: root.managed; default-playing: root.initial;
        playing: root.managed ? root.confirmed : self.default-playing;
        autoplay-interval: 600ms; reduced-motion: true;
        slides: [{label:"Design"},{label:"Assets"},{label:"Review"},{label:"Publish"}];
        playback-change(on) => { root.log(on ? "p" : "s"); }
        index-change(i,reason) => { root.log(reason+i); }
    }
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).PlaybackProbe;
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],
  loader:{'.svg':'dataurl'},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const controlled=[['base',100],['click',75],['click',700],['confirm',750],['click',70],['click',70],
  ['pause',750],['confirm',80],['pause',720],['click',90],['confirm',730],['pause',100]];
const defaults=[['base',100],['click',720],['click',750],['click',720]];
async function capture(){
  const browser=await chromium.launch({channel:'chrome'});
  const cases=[];
  try{
    for(const rtl of [false,true])for(const managed of [true,false]){
      const p=await browser.newPage({reducedMotion:'reduce',viewport:{width:400,height:220}});
      await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
      await p.addScriptTag({content:code});
      const cfg={rtl,probe:true,scheme:+rtl,play:true,wide:true,circular:true,exercise:true,interval:600,
                 playbackDefault:true,playbackChecked:managed?false:undefined};
      await p.evaluate(o=>show(o),cfg);
      const play=p.locator('.fui-CarouselAutoplayButton');
      await play.waitFor();
      const box=await play.boundingBox(),x=box.x+box.width/2,y=box.y+box.height/2;
      const steps=[];
      for(const [op,ms] of managed?controlled:defaults){
        if(op==='click')await p.mouse.click(x,y);
        if(op==='confirm'||op==='pause')await p.evaluate(o=>show(o),{...cfg,preserveEvents:true,playbackChecked:op==='confirm'});
        await p.waitForTimeout(ms);
        const state=await play.evaluate(el=>({checked:el.getAttribute('aria-pressed')==='true',
          path:el.querySelector('svg path').getAttribute('d'),page:window.carousel.activeIndex,events:events.join('-')}));
        steps.push({op,ms,...state});
      }
      cases.push({managed,rtl,x,y,steps});
      await p.close();
    }
    fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(cases,null,2));
  }finally{await browser.close()}
}
async function run(){
  if(!process.argv.includes('--replay'))await capture();
  const cases=utf8.json(path.join(dir,'tests.json'));
  const icons=new Set(),rows=[];
  const paths=['Play','Pause'].map(name=>utf8.read(path.resolve(__dirname,'../icons/fluent/'+name+'Circle20Regular.svg')).match(/<path d="([^"]+)"/)[1]);
  assert.notEqual(paths[0],paths[1]);
  assert.deepEqual(cases.map(c=>[c.rtl,c.managed]),[[false,true],[false,false],[true,true],[true,false]]);
  for(const {managed,rtl,x,y,steps} of cases){
    const ui=new Probe({managed,rtl,initial:true});
    ui.window.dispatchEvent({type:'window-active-changed',active:true});
    for(const {op,ms,checked,page,events,path:svg} of steps){
      assert.equal(svg,paths[Number(checked)]);
      icons.add(svg);
      if(op==='click')for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
        ui.window.dispatchEvent({type,position:{x,y},button:'left'});
      if(op==='confirm'||op==='pause')ui.confirmed=op==='confirm';
      await wait(ms);
      rows.push({managed,rtl,op,expected:[checked,checked,checked,page,events],
                 actual:[ui.checked,ui.playing,ui.pause_icon,ui.page,ui.events]});
    }
    ui.hide();
  }
  fs.writeFileSync(path.join(dir,'result.json'),JSON.stringify(rows,null,2));
  assert.equal(icons.size,2);
  assert.equal(rows.length,32);
  const errors=rows.filter(r=>JSON.stringify(r.expected)!==JSON.stringify(r.actual));
  console.log(rows.length,'states',errors.length,'errors',errors.slice(0,2));
  assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
