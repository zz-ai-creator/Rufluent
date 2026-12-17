const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toolbar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const vertical of [false,true])for(const size of ['medium','small','large']){
 const c={id:tests.length,dark,rtl,vertical,size,steps:[]};
 const p=await browser.newPage({viewport:vertical?{width:160,height:400}:{width:400,height:100}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 c.boxes=await p.evaluate(o=>show(o),c);
 const save=name=>p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
 await save('base');
 const next=rtl?'ArrowLeft':'ArrowRight';
 for(const k of ['Tab','Enter',next,'Space','ArrowDown','Enter',next,'Enter',next,'Space','Enter','End','Enter',next,'Home','ArrowUp']){
   await p.keyboard.press(k);
   c.steps.push(await p.evaluate(key=>({key,focus:document.activeElement.ariaLabel,events:[...events],
     checked:[...document.querySelectorAll('[aria-pressed=true],[aria-checked=true]')].map(el=>el.ariaLabel)}),k));
 }
 await p.waitForTimeout(300);
 await save('final');
 c.clicks=[];
 for(const index of [2,1,5,7,0]){
   const [,x,y,w,h]=c.boxes[index];
   await p.mouse.click(x+w/2,y+h/2);
   c.clicks.push(await p.evaluate(index=>({index,focus:document.activeElement.ariaLabel,events:[...events],
      checked:[...document.querySelectorAll('[aria-pressed=true],[aria-checked=true]')].map(el=>el.ariaLabel)}),index));
 }
 await p.mouse.move(1,1);await p.waitForTimeout(300);
 await save('clicked');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
