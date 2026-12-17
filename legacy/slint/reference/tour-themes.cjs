const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/tour-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tour.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let scheme=0;scheme<7;scheme++)for(const brand of [false,true])for(const rtl of [false,true]){
 const cfg={scheme,brand,offset:false,rtl,count:rtl},id=tests.length;
 const p=await browser.newPage({viewport:{width:416,height:340}});
 p.on('pageerror',err=>console.error(err.message));
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);await p.getByText("Explore").click();await p.mouse.move(8,8);
 await p.waitForSelector('.fui-TeachingPopoverSurface',{timeout:2500});
 await p.waitForTimeout(520);
 if(rtl){await p.getByText('Next',{exact:true}).click();await p.mouse.move(8,8);await p.waitForTimeout(250)}
 const boxes=await p.evaluate(()=>[...document.querySelectorAll('[class*="fui-Teaching"],.fui-Button')].filter(e=>e.getBoundingClientRect().height).map(e=>{
 const {x,y,width,height}=e.getBoundingClientRect();
 return [e.classList[0],x,y,width,height];
 }));
 await p.screenshot({path:path.join(dir,id+'.png')});
 tests.push({...cfg,id,page:rtl?1:0,boxes});
 await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
