const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-edge');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-control.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(let id=0;id<20;id++){
  const cfg=id>=16?{multiple:true,reverse:!!(id&1)}:{multiple:!!(id&1),lock:!!(id&2),value:!!(id&4),group:!!(id&8)};
  const p=await browser.newPage({viewport:{width:480,height:400},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('.fui-NavCategoryItem');
  await p.waitForTimeout(300);
  const steps=[];
  const first=cfg.reverse?'B':'A',second=cfg.reverse?'A':'B';
  const sequence=id>=16?['',second,'single',id<18?first:second,'multi',first,'single','multi','Home']:['', 'B',cfg.lock?'One':'Two','Help','Home','A','A','B'];
  for(const label of sequence){
    let point=null;
    if(label==='single'||label==='multi')await p.evaluate(v=>change(v),label==='multi');
    else if(label){
      const box=await p.getByText(label,{exact:true}).boundingBox({timeout:1200});
      point={x:box.x+box.width/2,y:box.y+box.height/2};
      await p.mouse.click(point.x,point.y);
    }
    await p.waitForTimeout(60);
    steps.push({label,point,state:await p.evaluate(()=>window.state())});
  }
  assert.equal(new Set(steps.map(s=>s.state[3])).size,id>=16?5:8);
  tests.push({...cfg,steps});
  await p.close();
 }
 fs.writeFileSync(path.join(dir,'control.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
