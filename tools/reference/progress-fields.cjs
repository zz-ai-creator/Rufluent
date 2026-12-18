const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['progress-fields.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/progress-fields'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:320,height:400},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ProgressBar')
      const key=scheme+'-'+scale
      await page.waitForFunction(()=>document.getAnimations().some(a=>a.effect.getTiming().iterations===Infinity))
      await page.evaluate(async()=>{
        await document.fonts.ready
        for(const anim of document.getAnimations()){
          if(anim.effect.getTiming().iterations!==Infinity)continue
          anim.pause()
          await anim.ready
          anim.currentTime=0
        }
      })
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('[role=progressbar]').evaluateAll(nodes=>nodes.map(el=>{
        const resolve=attr=>(el.getAttribute(attr)||'').split(' ').filter(Boolean).map(id=>document.getElementById(id).textContent.trim())
        const {x,y,width,height}=el.getBoundingClientRect()
        return {label:resolve('aria-labelledby'),descriptions:resolve('aria-describedby'),
          now:el.ariaValueNow,tabIndex:el.tabIndex,box:{x,y,width,height},
          fill:getComputedStyle(el.querySelector('.fui-ProgressBar__bar')).backgroundColor}
      }))
      assert.equal(rows.length,5)
      report.cases[key]={hashes,rows}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
