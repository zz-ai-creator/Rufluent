const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/popover-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'popover.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(const trap of [false,true])for(const rtl of [false,true]){
  const cfg={mode:'click',trap,rtl,dual:true,surfaceLabel:'Options'};
  const p=await browser.newPage({viewport:{width:520,height:300},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('button');
  const session=await p.context().newCDPSession(p);
  const steps=[];
  for(const key of ['base','Tab','Enter','Escape','Space','Escape']){
    if(key!=='base')await p.keyboard.press(key);
    await p.waitForTimeout(140);
    const {nodes}=await session.send('Accessibility.getFullAXTree');
    const visible=nodes.filter(n=>!n.ignored);
    const panel=visible.find(n=>['dialog','group'].includes(n.role.value)&&n.name?.value==='Options');
    const trigger=visible.find(n=>n.role.value==='button'&&n.name.value==='Details');
    const property=(n,k)=>n?.properties.find(v=>v.name===k)?.value.value;
    const expanded=await p.locator('button').first().getAttribute('aria-expanded')==='true';
    assert.equal(expanded,!!panel);
    assert(trigger);assert.equal(property(trigger,'expanded'),expanded);
    const children=panel?visible.filter(n=>n.role.value==='button'&&panel.childIds.includes(n.nodeId)).map(n=>n.name.value):[];
    if(panel)assert.deepEqual(children,['Action','Second']);
    steps.push({key,expanded,trigger:!!trigger,role:panel?.role.value||'',name:panel?.name.value||'',modal:!!property(panel,'modal'),children});
  }
  console.log(trap,rtl,JSON.stringify(steps[2]));
  tests.push({trap,rtl,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
