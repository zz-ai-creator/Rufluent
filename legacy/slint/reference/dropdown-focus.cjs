const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const dpi=Number(process.argv[2]||100);
assert([100,125,150].includes(dpi));
const suite=process.argv[3]||'dropdown-focus';
assert(['dropdown-focus','combobox-focus'].includes(suite));
const editable=suite==='combobox-focus';
const dir=path.resolve(__dirname,'../.local/'+suite+(dpi===100?'':'-'+dpi));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dropdown-focus.jsx')],
  write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
  const browser=await chromium.launch({channel:'chrome',args:['--force-device-scale-factor='+dpi/100]});
  try{
    const tests=[];
    for(const scheme of [7,8,0,1,2,3,4,5,6]){
      const p=await browser.newPage({deviceScaleFactor:dpi/100,viewport:{width:560,height:192}});
      await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
      await p.addScriptTag({content:code});
      await p.evaluate(s=>show(s),{scheme,editable});
      await p.addStyleTag({content:'button{transition:none!important}'});
      const steps=[];
      for(let i=0;i<12;i+=editable?2:1){
        await p.keyboard.press('Tab');
        const trigger=p.locator(editable?'.fui-Combobox':'.fui-Dropdown').nth(Math.floor(i/2));
        const clear=trigger.locator(editable?'.fui-Combobox__clearIcon':'.fui-Dropdown__clearButton');
        assert(await (i%2?clear:trigger.getByRole('combobox')).evaluate(el=>el===document.activeElement));
        await trigger.evaluate(async el=>{
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
          await Promise.all(el.getAnimations({subtree:true}).map(a=>a.finished));
        });
        assert.equal(await trigger.getByRole('combobox').evaluate(el=>el.value||el.innerText),'Review');
        const field=await trigger.boundingBox();
        assert(Math.abs(field.width-250)<0.1);
        const stroke=await trigger.evaluate(el=>parseFloat(getComputedStyle(el).borderTopWidth));
        assert(Math.abs(stroke*dpi/100-Math.floor((scheme>=7?2:1)*dpi/100))<.01);
        const {x,y,width,height}=await clear.boundingBox();
        await p.screenshot({path:path.join(dir,'react-'+scheme+'-'+steps.length+'.png')});
        steps.push({key:'Tab',index:i,field,box:[x,y,width,height]});
      }
      tests.push({id:scheme,scheme,steps});
      await p.close();
    }
    fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
  }finally{await browser.close()}
})();
