const kind=process.argv[2];
if(!['checkbox','switch'].includes(kind))throw Error('Expected checkbox or switch');
const check=kind==='checkbox',component=check?'Checkbox':'Switch',active=check?3:2;
const schemes=Array.from({length:9},(_,i)=>i);
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/'+kind+'-states');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,kind+'.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:check?768:640,height:384}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const scheme of schemes)for(const rtl of [false,true]){
   const c={id:tests.length,scheme,rtl};
   await p.evaluate(o=>show(o),c);
   await p.waitForTimeout(250);
   assert.equal(await p.getByRole(kind,{name:'Preview'}).count(),check?48:24);
   c.boxes=await p.locator('.fui-'+component).evaluateAll(list=>list.map(item=>['indicator','label'].map(name=>{
    const {x,y,width,height}=item.querySelector('[class*="__'+name+'"]').getBoundingClientRect();
    return [x,y,width,height].map(Math.round);
   })));
   c.roots=await p.locator('.fui-'+component).evaluateAll(els=>els.map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect();
    return [x,y,width,height].map(Math.round);
   }));
   c.frames=[];
   const save=async (name,index)=>{
    await p.waitForTimeout(check?60:260);
    c.frames.push({name,index});
    await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')});
   };
   assert.deepEqual(await p.evaluate(()=>Array.from(document.querySelectorAll('input'),e=>e.indeterminate?2:Number(e.checked)).slice(0,3)),check?[0,1,2]:[0,1,0]);
   await p.mouse.move(1,1);
   await p.mouse.click(1,1);
   for(let i=0;i<active;i++){
    await p.keyboard.press('Tab');
    assert.equal(await p.evaluate(()=>[...document.querySelectorAll('input')].indexOf(document.activeElement)),i);
    await save('focus'+i,i);
   }
   for(let i=0;i<active;i++){
    const [x,y,w,h]=c.boxes[i][0];
    await p.mouse.move(x+w/2,y+h/2);await save('hover'+i,i);
    await p.mouse.down();await save('press'+i,i);
    await p.mouse.up();await save('click'+i,i);
   }
   tests.push(c);
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
