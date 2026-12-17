const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tabs');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tabs.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const vertical of [false,true])for(const size of ['medium','small','large']){
 const c={id:tests.length,dark,rtl,size,vertical,auto:size==="small",steps:[]};
 const p=await browser.newPage({viewport:{width:600,height:320}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 c.boxes=await p.evaluate(o=>show(o),c);
 const save=name=>p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
 assert.equal(await p.getByRole('tablist',{name:'transparent'}).count(),1);
 await save('base');
 const next=vertical?'ArrowDown':rtl?'ArrowLeft':'ArrowRight';
 for(const k of ['Tab',next,'Space',next,'Enter','Space',next,'End','Home',next,'Tab',next,'Space']){
   await p.keyboard.press(k);
   c.steps.push(await p.evaluate(key=>({key,focus:document.activeElement.innerText,events:[...events],
     checked:[...document.querySelectorAll('[aria-selected=true]')].map(el=>el.innerText)}),k));
 }
 await p.waitForTimeout(300);
 await save('final');
 c.clicks=[];
 for(const index of [0,1,6,11,14]){
   const [,x,y,w,h]=c.boxes[index];
   await p.mouse.click(x+w/2,y+h/2);
   c.clicks.push(await p.evaluate(index=>({index,focus:document.activeElement.innerText,events:[...events],
      checked:[...document.querySelectorAll('[aria-selected=true]')].map(el=>el.innerText)}),index));
 }
 await p.mouse.move(1,1);await p.waitForTimeout(300);
 await save('clicked');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
