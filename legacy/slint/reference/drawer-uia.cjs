const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer-focus.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(const mode of ['modal','alert','non-modal','inline','nav'])for(const rtl of [false,true]){
  const kind=['inline','nav'].includes(mode)?mode:'overlay';
  const cfg={kind,mode,rtl,label:rtl||kind!=='overlay'?'Workspace':undefined};
  const p=await browser.newPage({viewport:{width:540,height:440},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('button');
  const session=await p.context().newCDPSession(p);
  const steps=[];
  const sequence=kind==='overlay'?['base','Tab','Enter','Tab','Escape','Enter','outside']:['base','Tab','Enter','Tab','Escape'];
  for(const key of sequence){
    if(key==='outside')await p.mouse.click(rtl?40:500,300);
    else if(key!=='base')await p.keyboard.press(key);
    await p.waitForTimeout(260);
    const {nodes}=await session.send('Accessibility.getFullAXTree');
    const visible=nodes.filter(n=>!n.ignored);
    const panel=visible.find(n=>['dialog','alertdialog','navigation','complementary','region'].includes(n.role.value)||n.name?.value==='Workspace');
    const modal=!!panel?.properties.find(v=>v.name==='modal')?.value.value;
    const focus=await p.evaluate(()=>document.activeElement.getAttribute('aria-label')|| (document.activeElement.tagName==='BUTTON'?document.activeElement.innerText:''));
    assert.equal(!!panel,!['base'].includes(key)&&steps.length>=2&&!(kind==='overlay'&&(key==='Escape'||key==='outside'&&mode==='modal')));
    steps.push({key,role:panel?.role.value||'',name:panel?.name?.value||'',modal,focus});
  }
  console.log(mode,rtl,JSON.stringify(steps[2]),steps.map(o=>o.focus+'@'+o.role).join(','));
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
