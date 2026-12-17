const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const provider=process.argv.includes('--provider');
const dir=path.resolve(__dirname,provider?'../.local/swatch-provider':'../.local/swatch-grid');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'swatch-grid.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:480,height:240}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let scheme=0;scheme<(provider?9:2);scheme++)for(const rtl of [false,true])for(const size of ['medium','extra-small','small','large']){
 const c={id:tests.length,scheme,dark:scheme===1,rtl,size,steps:[]};
 c.boxes=await p.evaluate(o=>show(o),c);
 const save=name=>p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
 assert.equal(await p.getByRole('grid',{name:'Palette'}).count(),1);
 await save('base');
 if(scheme>1){
  fs.writeFileSync(path.join(dir,c.id+'.json'),JSON.stringify({scheme,rtl,scale:['extra-small','small','medium','large'].indexOf(size)}));
  tests.push(c);continue;
 }
 const next=rtl?'ArrowLeft':'ArrowRight';
 for(const k of ['Tab','ArrowUp','ArrowDown',next,'ArrowDown','Space','ArrowDown','Enter','ArrowUp','Home','End',next,next,'ArrowDown',next,'ArrowDown','Space',next,'Enter',next,'Home',next,'ArrowDown','ArrowUp','End','ArrowDown','ArrowDown','ArrowUp','Home','End']){
   await p.keyboard.press(k);
   c.steps.push(await p.evaluate(key=>({key,focus:document.activeElement.ariaLabel,events:[...events],
     checked:[...document.querySelectorAll('[aria-selected=true],[aria-checked=true]')].map(el=>el.ariaLabel)}),k));
 }
 await p.waitForTimeout(300);
 await save('final');
 c.clicks=[];
 for(const index of [0,1,5,9,10]){
   const [,x,y,w,h]=c.boxes[index];
   await p.mouse.click(x+w/2,y+h/2);
   c.clicks.push(await p.evaluate(index=>({index,focus:document.activeElement.ariaLabel,events:[...events],
      checked:[...document.querySelectorAll('[aria-selected=true],[aria-checked=true]')].map(el=>el.ariaLabel)}),index));
 }
 await p.mouse.move(1,1);await p.waitForTimeout(300);
 await save('clicked');
 tests.push(c);
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
