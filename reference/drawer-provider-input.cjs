const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/drawer-provider');
const Probe=slint.loadFile(path.resolve(__dirname,'../gallery/only-drawer.slint'),{style:'fluent',quiet:true}).Demo;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const demo=new Probe({workspaces:true,extra:512});
 await wait(480);
 assert.equal(demo.placement,'top');
 const wheel=deltaY=>demo.window.dispatchEvent({type:'pointer-scrolled',position:{x:120,y:150},deltaX:0,deltaY});
 wheel(-80);
 await wait(80);
 assert.equal(demo.placement,'middle');
 const frame=demo.header_opacity;
 await wait(220);
 assert.equal(demo.header_opacity,1);
 wheel(-900);
 await wait(320);
 assert.equal(demo.placement,'bottom');
 assert.equal(demo.footer_opacity,0);
 wheel(900);
 await wait(320);
 assert.deepEqual([demo.placement,demo.header_opacity,demo.footer_opacity],['top',0,1]);
 console.log("Wheel top/middle/bottom/top, header opacity after 80ms",frame);
 const rows=[];
 for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
  const ui=new Probe({rtl:c.rtl,dark:c.dark,overlay:c.overlay,bottom:c.position==='bottom',at_end:c.position==='end',reduced:true});
  await wait(60);
  for(const s of c.steps){
   ui.extra=s.extent;
   await wait(20);
   if(s.offset!==null)ui.jump(s.offset);
   await wait(25);
   const actual=[ui.viewport,ui.offset,ui.placement,ui.header_opacity,ui.footer_opacity];
   const expected=[s.height,s.top,s.state,+s.header[0],+s.footer[0]];
   rows.push({overlay:c.overlay,position:c.position,dark:c.dark,extent:s.extent,offset:s.offset,actual,expected});
  }
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(rows,null,2));
 const bad=rows.filter(r=>JSON.stringify(r.actual)!==JSON.stringify(r.expected));
 console.log(rows.length,'steps',bad.length,'errors',bad.slice(0,2));
 assert.equal(rows.length,156);assert.equal(bad.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
