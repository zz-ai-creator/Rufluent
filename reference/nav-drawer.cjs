const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-drawer');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-drawer.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const small of [false,true])for(const end of [false,true]){
 const c={id:tests.length,dark,rtl,small,end,steps:[]};
 const p=await browser.newPage({viewport:{width:480,height:400}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 const save=async(frame,key)=>{
 await p.waitForTimeout(320);
 await p.evaluate(async()=>{await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));await Promise.allSettled(document.getAnimations().map(a=>a.finished))});
 const data=await p.evaluate(()=>({focus:document.activeElement.tagName==='BUTTON'?document.activeElement.innerText:'',
 events:events.join(''),current:document.querySelector('[aria-current=page]')?.innerText||'',
 boxes:[...document.querySelectorAll('button,.fui-NavSectionHeader,.fui-NavDivider,.fui-AppItemStatic,.fui-NavDrawer')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.classList.contains('fui-NavDrawer')?'Drawer':el.ariaLabel||el.innerText||'Divider',x,y,width,height]})
 }));
 c.steps.push({frame,key,...data});
 await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+frame+'.png')});
 };
 await save('base',null);
 for(const [name,frame] of [['Saved','saved'],['Close','closed'],['Open','reopen'],['Help','help']]){
 const el=p.getByRole('button',{name,exact:true});
 const {x,y,width,height}=await el.boundingBox({timeout:2000});
 const pt=[Math.floor(x+width/2),Math.floor(y+height/2)];
 await p.mouse.click(...pt);await p.mouse.move(1,1);await save(frame,pt);
 if(name==='Saved'){
 for(const [key,f] of [['ArrowDown','edit'],['ArrowDown','wrap'],['ArrowUp','back'],['Enter','enter']]){
 await p.keyboard.press(key);await save(f,key);
 }
 }
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
