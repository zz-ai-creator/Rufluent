const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tabs-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tab-replace.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];


 for(const rtl of [false,true])for(const vertical of [false,true])for(const auto of [false,true]){
   const c={rtl,vertical,auto,order:'ABCD',disabled:'C',steps:[]};
   const p=await browser.newPage();
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   await p.evaluate(o=>show(o),c);
   await p.waitForSelector('[role=tab]');
   await p.locator('[role=tablist]').evaluate((el,v)=>Object.assign(el.style,{position:'absolute',left:'16px',top:'16px',width:v?'140px':'460px'}),vertical);
   const session=await p.context().newCDPSession(p);
   for(let key of ['base','Tab',vertical?'ArrowDown':rtl?'ArrowLeft':'ArrowRight','Enter','Home','End','clickB','clickD']){
     if(key.startsWith('click')){
       const {x,y,width,height}=await p.locator('[data-key='+key.at(-1)+']').boundingBox();
       const px=Math.round(x+width/2),py=Math.round(y+height/2);
       await p.mouse.click(px,py);
       key='click '+px+' '+py;
     }else if(key!=='base')await p.keyboard.press(key);
     await p.waitForTimeout(60);
     const {nodes}=await session.send('Accessibility.getFullAXTree');
     const lists=nodes.filter(n=>n.role.value==='tablist');
     assert.equal(lists.length,1);
     const tabs=nodes.filter(n=>n.role.value==='tab').map(n=>{
       const state=k=>!!n.properties.find(x=>x.name===k)?.value.value;
       return {name:n.name.value,enabled:!state('disabled'),selected:state('selected'),focus:state('focused')};
     });
     assert.equal(tabs.length,4);
     const boxes=await p.locator('[role=tab]').evaluateAll(els=>els.map(el=>{
       const r=el.getBoundingClientRect();
       return [r.left-16,r.top-16,r.right-16,r.bottom-16];
     }));
     c.steps.push({key,boxes,label:lists[0].name.value,tabs});
   }
   tests.push(c);
   await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
