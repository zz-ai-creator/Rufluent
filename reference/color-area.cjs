const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const themed=process.argv.includes('--themes');
const dir=path.resolve(__dirname,themed?'../.local/color-themes':'../.local/color-area');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'color-area.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const scheme of (themed?Array.from({length:9},(_,i)=>i):[0,1]))for(const rtl of [false,true])for(const square of [false,true]){
 const c={id:tests.length,scheme,dark:scheme===1,rtl,square,steps:[]};
 const p=await browser.newPage({viewport:{width:400,height:440}});
 await p.route('**/transparent-pattern.png',r=>r.fulfill({contentType:'image/svg+xml',path:path.resolve(__dirname,'../base/checker.svg')}));
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 p.on("requestfailed",r=>{c.failed=r.url()});
 await p.evaluate(o=>show(o),c);
 c.thumbs={};
 const save=async name=>{
 c.thumbs[name]=await p.evaluate(()=>[...document.querySelectorAll('.fui-ColorArea,.fui-ColorSlider,.fui-AlphaSlider')].map(el=>{
 const {x,y,width,height}=el.querySelector('[class*="__thumb"]').getBoundingClientRect();
 return [el.querySelector('input').ariaLabel,Math.round(x),Math.round(y),width,height]}));
 await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
 };
 assert.equal(await p.getByRole('slider').count(),4);
 await p.waitForTimeout(120);
 c.boxes=await p.evaluate(()=>[...document.querySelectorAll('.fui-ColorArea,.fui-ColorSlider,.fui-AlphaSlider')].map(el=>{
 const {x,y,width:w,height:h}=el.getBoundingClientRect();
 return [el.querySelector('input').ariaLabel,x,y,w,h]}));
 const record=async key=>c.steps.push(await p.evaluate(key=>({key,title:[current.h, ...[current.s,current.v,current.a].map(v=>Math.round(v*100)),count].join('/')}),key));
 await save('base');
 for(const k of ['Tab','ArrowLeft','ArrowUp','ArrowRight','ArrowDown','ArrowUp']){
 await p.keyboard.press(k);await record(k);
 }
 await save('final');
 for(const k of ['Home','Home','ArrowUp','End','End','ArrowRight','Tab','ArrowRight','Tab','ArrowDown']){
 await p.keyboard.press(k);await record(k);
 }
 await save('tabbed');
 for(const [x,y] of [[125,201],[246,360],[96,396],[225,90]]){
 await p.mouse.click(x,y);await record([x,y]);
 }
 await save('clicked');
 for(const point of [[120,250,.1],[394,10,.3],[12,370,.5],[270,180,.95]]){
 const [x,y,t]=point;
 await p.mouse.move(x,y);
 if(t===.1)await p.mouse.down();
 if(t===.95)await p.mouse.up();
 await record(point);
 }
 await save('drag');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
