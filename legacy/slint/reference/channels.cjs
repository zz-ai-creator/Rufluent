const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/channels');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'channels.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const vertical of [false,true])for(const square of [false,true]){
 const c={id:tests.length,dark,rtl,vertical,square,steps:[]};
 const p=await browser.newPage({viewport:{width:400,height:360}});
 await p.route('**/transparent-pattern.png',r=>r.fulfill({contentType:'image/svg+xml',path:path.resolve(__dirname,'../base/checker.svg')}));
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 p.on("requestfailed",r=>{c.failed=r.url()});
 await p.evaluate(o=>show(o),c);
 c.thumbs={};
 const save=async name=>{
 c.thumbs[name]=await p.evaluate(()=>[...document.querySelectorAll('input')].map(el=>{
 const {x,y,width,height}=el.parentElement.querySelector('[class*="__thumb"]').getBoundingClientRect();
 return [el.ariaLabel,Math.round(x),Math.round(y),width,height]}));
 await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
 };
 assert.equal(await p.getByRole('slider').count(),5);
 await p.waitForTimeout(120);
 c.boxes=await p.evaluate(()=>[...document.querySelectorAll('input')].map(el=>{
 const {x,y,width:w,height:h}=el.parentElement.getBoundingClientRect();
 return [el.ariaLabel,x,y,w,h]}));
 const record=async key=>c.steps.push(await p.evaluate(key=>({key,title:[current.h, ...[current.s,current.v,current.a].map(v=>Math.round(v*100)),count].join('/')}),key));
 await save('base');
 for(const k of ['Tab','ArrowRight','ArrowUp','Tab','Home','ArrowRight','Tab','End','ArrowDown','Tab','ArrowLeft','Tab','ArrowUp']){
 await p.keyboard.press(k);await record(k);
 }
 await save('final');
 for(const [label,x,y,w,h] of c.boxes){
 const point=[x+w/2,y+h/2];await p.mouse.click(...point);await record(point);
 }
 await save('clicked');
 for(const [label,x,y,w,h] of c.boxes){
 for(const t of [.1,.8,.95]){
 const point=[x+w*(vertical?.5:t),y+h*(vertical?t:.5)];
 await p.mouse.move(...point);
 if(t===.1)await p.mouse.down();
 if(t===.95)await p.mouse.up();
 await record([...point,t]);
 }
 }
 await save('drag');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
