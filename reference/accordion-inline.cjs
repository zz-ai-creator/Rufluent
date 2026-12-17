const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dpi=Number(process.argv[2]||100);
assert([100,125,150,175,200].includes(dpi));
const dir=path.resolve(__dirname,'../.local/accordion-inline'+(dpi===100?'':'-'+dpi));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'accordion-inline.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const scheme of [0,1,7,8])for(const rtl of [false,true]){
 const c={id:tests.length,scheme,rtl,steps:[],frames:{}};
 const p=await browser.newPage({deviceScaleFactor:dpi/100,viewport:{width:300,height:400}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 const save=async name=>{
   await p.waitForTimeout(360);
   c.frames[name]=await p.evaluate(()=>[...document.querySelectorAll('button,.fui-AccordionPanel,.fui-AccordionHeader__expandIcon,.fui-AccordionHeader__icon')].map(el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height];
   }).filter(b=>b[4]));
   await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
 };
 await save('base');
 for(const key of ['Tab','ArrowUp','ArrowDown','Space','ArrowDown','Enter','ArrowDown','Home','End','Enter','ArrowUp']){
   await p.keyboard.press(key);
   c.steps.push(await p.evaluate(key=>({key,focus:document.activeElement.textContent,log:events.join('-'),
    open:[...document.querySelectorAll('button')].map((e,i)=>e.ariaExpanded==='true'?'abcd'[i]:'').join('')}),key));
   if(c.steps.length===4)await save('middle');
   if(c.steps.length===6)await save('expanded');
 }
 await save('final');
 c.pointer=[];
 for(const index of [1,0,2,3]){
   const box=await p.locator('button').nth(index).boundingBox();
   const x=box.x+box.width/2,y=box.y+box.height/2;
   await p.mouse.click(x,y);
   await p.waitForTimeout(275);
   c.pointer.push(await p.evaluate(({x,y})=>({x,y,log:events.join('-'),
     open:[...document.querySelectorAll('button')].map((e,i)=>e.ariaExpanded==='true'?'abcd'[i]:'').join('')}),{x,y}));
 }
 await save('clicked');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
