const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/overflow');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'overflow.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const vertical of [false,true])for(const start of [false,true])for(const min of [0,2]){
 const c={id:tests.length,dark:start,rtl:min===2,vertical,start,min,steps:[]};
 const p=await browser.newPage({viewport:{width:400,height:300}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 for(const extent of [220,194,193,162,138,106,74,35,106,162,194,220]){
    await p.evaluate(({vertical,extent})=>document.querySelector('#strip').style[vertical?'height':'width']=extent+'px',{vertical,extent});
    await p.waitForTimeout(180);
    const labelsNow=()=>p.evaluate(()=>[...document.querySelectorAll('#strip button,#strip [data-line]')].filter(el=>el.offsetWidth).map(el=>el.ariaLabel||'|').join(''));
    const labels=await labelsNow();
    if(c.steps.length===2){
      await p.evaluate(()=>swap());await p.waitForTimeout(240);
      c.swapped=await labelsNow();
      await p.screenshot({path:path.join(dir,'react-'+c.id+'-swap.png')});
      await p.evaluate(()=>swap());await p.waitForTimeout(240);
      assert.equal(await labelsNow(),labels);
    }
    await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+c.steps.length+'.png')});
    c.steps.push({extent,labels});
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
