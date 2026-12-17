const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const overlay of [false,true])for(const position of ['start','end','bottom']){
 const c={id:tests.length,dark,rtl,overlay,position,steps:[]};
 const p=await browser.newPage({viewport:{width:540,height:440}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 const save=async(frame,key)=>{
 await p.waitForTimeout(100);
 await p.evaluate(async()=>{await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));await Promise.allSettled(document.getAnimations().map(a=>a.finished))});
 const data=await p.evaluate(()=>({focus:document.activeElement.tagName==='BUTTON'?document.activeElement.ariaLabel||document.activeElement.innerText:'',
 events:events.join(''),current:document.querySelector('[aria-current=page]')?.innerText||'',
 boxes:[...document.querySelectorAll('button,h2,[data-body],.fui-InlineDrawer,.fui-OverlayDrawer')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.matches('.fui-InlineDrawer,.fui-OverlayDrawer')?'Drawer':el.ariaLabel||el.innerText,x,y,width,height]})
 }));
 c.steps.push({frame,key,...data});
 await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+frame+'.png')});
 };
 await save('base',null);
 for(const name of ['Back','Close','Open','Escape',...(overlay?['Open','Outside','Open']:[]),'Save']){
 let pt;
 if(name==='Escape'){pt=name;await p.keyboard.press(pt)}
 else{
 if(name==='Outside')pt=position==='bottom'?[200,40]:[(position==='end')!==rtl?30:510,200];
 else{
 const {x,y,width,height}=await p.getByRole('button',{name,exact:true}).boundingBox({timeout:2000});
 pt=[Math.floor(x+width/2),Math.floor(y+height/2)];
 }
 await p.mouse.click(...pt);await p.mouse.move(1,1);
 }
 await save(name+c.steps.length,pt);
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
