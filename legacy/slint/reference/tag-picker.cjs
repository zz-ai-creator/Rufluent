const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const scroll=process.argv.includes('--scroll');
const dir=path.resolve(__dirname,scroll?'../.local/tag-picker-scroll':'../.local/tag-picker');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-picker.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let id=0;id<6;id++){
 const cfg=scroll?{id,top:[4,302,148,290,280,12][id],left:[36,36,36,100,-30,36][id],long:id<3||id===5,size:'medium',button:false,dark:!!(id%2),rtl:id===4||id===5}:{id,size:['medium','large','extra-large','medium','medium','medium'][id],button:id===3,rtl:id===2,dark:!!(id%2)};
 const steps=[];
 const p=await browser.newPage({viewport:{width:416,height:340}});
 p.on('pageerror',err=>console.error(err.message));
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
 await p.waitForSelector('[role=combobox]',{timeout:2500});
 for(const action of scroll ? (id===5 ? ['Tab','ArrowUp','PageUp','PageDown','Home','ArrowUp','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowDown','ArrowDown','Escape'] : ['Tab','ArrowDown','End','ArrowDown','ArrowUp','Home','ArrowUp','Escape']) : id===4 ? [[120,40],[80,194],[80,112],[359,40],[85,149],[106,40],[359,40],[10,10]] :
 id===5 ? ['Tab','m','o','Backspace','Backspace','ArrowDown','Enter','Escape'] : ['base','Tab','ArrowDown','ArrowDown','Enter','ArrowDown','End','Enter','Escape','Backspace','Backspace']){
 const key=Array.isArray(action)?'click':action,target=Array.isArray(action)?action:null;
 if(target)await p.mouse.click(...target);else if(key!=='base')await p.keyboard.press(key);await p.waitForTimeout(250);
 const data=await p.evaluate(()=>[...document.querySelectorAll('[class*="fui-Tag"],[role=listbox]')].filter(e=>e.getBoundingClientRect().height).map(e=>{
 const {x,y,width,height}=e.getBoundingClientRect(),s=getComputedStyle(e);
 return [e.classList[0],x,y,width,height,e.textContent,e.ariaSelected,e.ariaExpanded,e.getAttribute('data-activedescendant-focusvisible'),document.activeElement===e,s.backgroundColor,s.color];
 }));
 const tags=data.filter(x=>x[0]==='fui-Tag'),options=data.filter(x=>x[0]==='fui-Option');
 const title=[data.some(x=>x[9])?'Picker':'IdlePicker',+!!options.length,options.findIndex(x=>x[8]!==null),tags.findIndex(x=>x[9]),...Array.from({length:3},(_,i)=>tags[i]?.[5]||'')].join('/');
 await p.screenshot({path:path.join(dir,id+'-'+steps.length+'.png')});
 const query=await p.locator('input').count()?await p.locator('input').first().inputValue():'';
 const panel=await p.evaluate(()=>{const el=document.querySelector('.fui-Listbox[role=listbox]');if(!el||!el.clientHeight)return null;const b=el.getBoundingClientRect();return [b.x,b.y,b.width,b.height,el.scrollTop,el.scrollHeight,el.clientWidth]});
 steps.push({key,target,panel,title:title+'/'+query,boxes:data.map(x=>x.slice(0,5))});
 }
 if(scroll)console.log(id,steps[1].panel,steps.map(s=>s.title.split('/')[2]+'@'+(s.panel?.[4]??'-')).join(' '));else console.log(id,steps.map(s=>s.title).join(' '));
 tests.push({...cfg,steps});fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));await p.close();
 }
 }finally{await browser.close()}
})();
