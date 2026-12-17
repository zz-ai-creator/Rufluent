const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tab-icons');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tab-icons.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const vertical of [false,true])for(const size of ['medium','small','large']){
 const c={id:tests.length,dark,rtl,size,vertical,auto:false,steps:[]};
 const p=await browser.newPage({viewport:{width:600,height:320}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 c.boxes=await p.evaluate(o=>show(o),c);
 const save=name=>p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
 assert.equal(await p.getByRole('tablist',{name:'transparent'}).count(),1);
 await save('base');
 for(const i of [0,6,10,14]){
 const [,x,y,w,h]=c.boxes[i];
 await p.mouse.move(x+w/2,y+h/2);
 await save('hover'+i);
 await p.mouse.down();
 await save('press'+i);
 await p.mouse.move(1,1);await p.mouse.up();
 assert.equal(await p.getByRole('tab',{name:'Home',selected:true}).count(),4);
 }
 const [,x,y,w,h]=c.boxes[2];
 await p.mouse.click(x+w/2,y+h/2);
 await p.mouse.move(1,1);
 c.transition=await p.evaluate(()=>{
 const t=getComputedStyle(document.querySelector('[role=tab][aria-selected=true]'),'::after');
 return [t.transitionDuration,t.transitionTimingFunction];
 });
 await p.waitForTimeout(370);
 await save('selected');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
