const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const iconOnly=process.argv.includes('--icon-only');
const dir=path.resolve(__dirname,iconOnly?'../.local/button-icon-focus':'../.local/button-focus');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'button-focus.jsx')],
  write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try{
    const tests=[];
    for(const scheme of [7,8,0,1,2,3,4,5,6]){
      const p=await browser.newPage({viewport:{width:720,height:504}});
      await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
      await p.addScriptTag({content:code});
      await p.evaluate(s=>show(s),{scheme,iconOnly});
      await p.addStyleTag({content:'button{transition:none!important}'});
      const steps=[];
      for(let i=0;i<45;i++){
        await p.keyboard.press('Tab');
        const button=p.locator('button:focus');
        assert.equal(await button.getAttribute('data-index'),String(i));
        await button.evaluate(el=>new Promise(resolve=>requestAnimationFrame(()=>resolve())));
        assert(await button.evaluate(el=>el.hasAttribute('data-fui-focus-visible')));
        const {x,y,width,height}=await button.boundingBox();
        if(iconOnly)assert.equal(await button.getAttribute('aria-label'),'Dismiss');
        const clip={x:i%5*144,y:Math.floor(i/5)*56,width:144,height:56};
        await p.screenshot({clip,path:path.join(dir,'react-'+scheme+'-'+i+'.png')});
        steps.push({key:'Tab',index:i,box:[x-clip.x,y-clip.y,width,height]});
      }
      tests.push({id:scheme,scheme,steps});
      await p.close();
    }
    fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
  }finally{await browser.close()}
})();
