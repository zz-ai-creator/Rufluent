// Recreate the layer at each phase to distinguish first paint from raster reuse.
const {chromium}=require('playwright-core')
const fs=require('node:fs')
const {capture}=require('./stable.cjs')
const code=require('esbuild').buildSync({entryPoints:['messages.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/message-single-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const results=[]
  try{
    for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,viewport:{width:640,height:360},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(()=>window.dark=true)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-MessageBar')
      for(const hint of ['auto','transform,opacity'])for(let i=0;i<20;i++){
        if(hint!=='auto'){
          await page.evaluate(()=>{
            for(const row of document.querySelectorAll('.fui-MessageBar'))
              Object.assign(row.style,{willChange:'auto',transform:'none',opacity:'1'})
          })
          await page.screenshot()
        }
        const rect=await page.evaluate(({scale,hint,i})=>{
          const row=[...document.querySelectorAll('.fui-MessageBar')].find(el=>el.textContent.includes('Offline'))
          Object.assign(row.style,{opacity:'.8',position:'relative',top:'-8px',
            transform:'translateY('+i/(20*scale)+'px)',willChange:hint})
          return row.getBoundingClientRect().toJSON()
        },{scale,hint,i})
        const shot=scale+'-'+hint+'-'+i+'.png'
        const hashes=await capture(page,root+'/'+shot)
        results.push({scale,hint,i,shot,hashes,rect})
      }
      await page.close()
    }
    fs.writeFileSync(root+'/index.json',JSON.stringify({browser:browser.version(),results},null,2))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
