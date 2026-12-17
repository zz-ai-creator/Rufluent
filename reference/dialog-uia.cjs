const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/dialog-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-v9.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(const mode of ['modal','alert','non-modal'])for(const rtl of [false,true])for(const keep of [false,true]){
  const p=await browser.newPage({viewport:{width:760,height:420},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),{mode,rtl,keep,...(rtl?{surfaceLabel:"Confirm changes",description:"Review before saving"}:{})});
  await p.waitForSelector('button');
  const session=await p.context().newCDPSession(p);
  const steps=[];
  for(const key of ['base','Tab','Enter','Escape','Space','Escape']){
    if(key!=='base')await p.keyboard.press(key);
    await p.waitForTimeout(220);
    const {nodes}=await session.send('Accessibility.getFullAXTree');
    const visible=nodes.filter(n=>!n.ignored);
    const panels=visible.filter(n=>['dialog','alertdialog'].includes(n.role.value));
    assert.equal(panels.length,Number(key==='Enter'||key==='Space'||(keep&&key==='Escape')));
    const panel=panels[0];
    const children=[];
    const visit=id=>{
      const n=nodes.find(x=>x.nodeId===id);
      if(!n)return;
      if(!n.ignored&&['button','StaticText'].includes(n.role.value))children.push([n.role.value,n.name.value]);
      if(n.role.value==='button')return;
      for(const child of n.childIds||[])visit(child);
    };
    if(panel)visit(panel.nodeId);
    const modal=!!panel?.properties.find(v=>v.name==='modal')?.value.value;
    steps.push({key,role:panel?.role.value||'',name:panel?.name.value||'',description:panel?.description?.value||'',modal,children});
  }
  console.log(mode,rtl,JSON.stringify(steps[2]));
  tests.push({mode,rtl,keep,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
