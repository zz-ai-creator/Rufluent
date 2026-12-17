const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tag-group');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-group.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const rtl of [false,true])for(const dark of [false,true])for(const mode of ["split","plain","mouse"]){
 const id=tests.length,circular=dark,plain=mode==="plain",mouse=mode==="mouse";
 const p=await browser.newPage({viewport:{width:600,height:160}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),{dark,rtl,circular});
 await p.locator('[data-part="ap"]').waitFor({timeout:2500});
 await p.waitForTimeout(180);
 const forward=rtl?"ArrowLeft":"ArrowRight",back=rtl?"ArrowRight":"ArrowLeft";
 const steps=[];
 for(const key of mouse ? ["ap","cp","bp","cs","dp","ds"] : plain ? ["Tab","Tab","Space",forward,"Enter",forward,"Space",forward,"Enter"] : ["Tab","Enter",forward,forward,"Space",forward,"Delete",forward,"Backspace","Enter"]){
  let point;
  if(mouse){
    const b=await p.locator(`[data-part="${key}"]`).boundingBox();
    point=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)];
    await p.mouse.click(...point);await p.mouse.move(300,145);
  }else await p.keyboard.press(key);
  await p.waitForTimeout(65);
  const state=await p.evaluate(()=>({part:document.activeElement.dataset.part,events,selected:Array.from(document.querySelectorAll('[aria-pressed=true]'),e=>e.dataset.part)}));
  const boxes=await p.locator("[data-part]").evaluateAll(els=>els.map(e=>{
    const {x,y,width,height}=e.getBoundingClientRect();return [e.dataset.part,x,y,width,height]
  }));
  steps.push({key,point,boxes,...state});
  await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
 }
 assert.equal(steps.at(-1).events,mouse?"+a+c-c+d-d":plain?"+x~y+z~x":"+a+c-c-d-a");
 assert.deepEqual(steps.at(-1).selected,mouse?["ap","yp"]:plain?["zp"]:["yp"]);
 tests.push({id,dark,rtl,circular,steps});
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
