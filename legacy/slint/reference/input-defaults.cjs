const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/input-defaults');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'input-defaults.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function run(){
 const browser=await chromium.launch({channel:'chrome'});
 const tests=[],modes=['outline','filled-darker','filled-lighter'];
 try{
  const p=await browser.newPage({viewport:{width:880,height:224}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(const [index,mode] of modes.entries()){
   const c={id:tests.length,scheme,rtl,mode,innerMode:modes[(index+1)%3]};
   c.boxes=await p.evaluate(o=>{
    show(o);
    return ['Input','Textarea','Select','SpinButton'].flatMap(name=>
     Array.from(document.querySelectorAll('.fui-'+name),(el,i)=>{
      const {x,y,width,height}=el.getBoundingClientRect();
      return [name,i,x,y,width,height];
     }));
   },c);
   assert.equal(c.boxes.length,16);
   await p.screenshot({path:path.join(dir,'react-'+c.id+'.png')});
   tests.push(c);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
}
run().catch(e=>{console.error(e);process.exitCode=1});
