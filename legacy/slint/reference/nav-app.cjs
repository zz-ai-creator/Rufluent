const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-app');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-app.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const small of [false,true]){
 const c={id:tests.length,dark,rtl,small,steps:[]};
 const p=await browser.newPage({viewport:{width:320,height:320}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 const save=frame=>p.screenshot({path:path.join(dir,'react-'+c.id+'-'+frame+'.png')});
 c.boxes=await p.evaluate(()=>[...document.querySelectorAll('.fui-AppItem,.fui-AppItemStatic,.fui-Hamburger')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.ariaLabel||el.innerText,x,y,width,height]}));
 assert.equal(c.boxes.length,8);
 const record=async key=>c.steps.push(await p.evaluate(key=>({key,events:events.join(''),focus:document.activeElement.ariaLabel||document.activeElement.innerText}),key));
 await save('base');
 for(const key of ['Tab','Enter','Tab','Space','Tab','Enter','Tab','Space','Tab','Enter']){
 await p.keyboard.press(key);await record(key);
 if(key==='Tab')await save('focus'+c.boxes.findIndex(b=>b[0]===c.steps.at(-1).focus));
 }
 await save('focus');
 for(const i of [0,1,2,4,5,6,7]){
 const [,x,y,w,h]=c.boxes[i];
 await p.mouse.move(x+w/2,y+h/2);await p.waitForTimeout(150);await save('hover'+i);
 await p.mouse.down();await p.waitForTimeout(150);await save('press'+i);
 await p.mouse.up();await record(i);
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
