const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/carousel-icons');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],
  loader:{'.svg':'dataurl'},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try{
    const cases=[];
    for(const scheme of [7,8,6,0,1,2,3,4,5])for(const rtl of [false,true]){
      const id=scheme*2+Number(rtl);
      const p=await browser.newPage({viewport:{width:400,height:220},reducedMotion:'reduce'});
      await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
      await p.addScriptTag({content:code});
      await p.evaluate(o=>show(o),{scheme,rtl,wide:true,brand:true,circular:true,play:true,probe:true});
      const play=p.locator('.fui-CarouselAutoplayButton');
      await play.waitFor();
      await p.addStyleTag({content:'button{transition:none!important}'});
      const b=await play.boundingBox(),point=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)];
      const steps=[];
      async function record(key,target){
        await p.waitForTimeout(60);
        const state=await play.evaluate(el=>{
          const box=node=>{const r=node.getBoundingClientRect();return [r.x,r.y,r.width,r.height]};
          return {box:box(el),icon:box(el.querySelector('svg')),pressed:el.getAttribute('aria-pressed')==='true',
            focus:el===document.activeElement?0:-1,page:window.carousel.activeIndex,events:events.join('-')};
        });
        await p.screenshot({path:path.join(dir,'react-'+id+'-'+steps.length+'.png')});
        steps.push({key,target,...state});
      }
      await record('base');
      await p.keyboard.press('Tab');await record('Tab');
      assert.equal(steps.at(-1).focus,0);
      await p.keyboard.down('Space');await record('press-Space');
      await p.keyboard.up('Space');await record('release-Space');
      await p.keyboard.press('Enter');await record('Enter');
      await p.mouse.move(...point);await record('move',point);
      await p.mouse.down();await record('down',point);
      await p.mouse.up();await record('up',point);
      await p.mouse.move(2,2);await record('move',[2,2]);
      await p.mouse.click(...point);await record('click',point);
      assert.deepEqual(steps.map(s=>s.pressed),[false,false,false,true,false,false,false,true,true,false]);
      cases.push({id,scheme,rtl,steps});
      await p.close();
    }
    fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(cases));
  }finally{await browser.close()}
})();
