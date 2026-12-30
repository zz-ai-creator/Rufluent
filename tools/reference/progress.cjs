const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['progress.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/progress-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const motion of ['no-preference','reduce']){
      const key=theme+'-'+scale+'-'+motion
      const page=await browser.newPage({viewport:{width:272,height:196},deviceScaleFactor:scale,reducedMotion:motion})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForFunction(()=>document.getAnimations().some(a=>a.effect.getTiming().iterations===Infinity))
      for(const time of [0,750,1500,2250,3000]){
        await page.evaluate(async t=>{
          const animations=document.getAnimations()
          for(const a of animations){a.pause();a.currentTime=t}
          await Promise.all(animations.map(a=>a.ready))
        },time)
        const rows=await page.locator('[role=progressbar]').evaluateAll(nodes=>nodes.map(el=>{
          const bar=el.querySelector('.fui-ProgressBar__bar')
          const {x,y,width,height}=el.getBoundingClientRect()
          const attr=k=>el.getAttribute('aria-'+k)
          return {label:attr('label'),min:attr('valuemin'),max:attr('valuemax'),now:attr('valuenow'),
            x,y,width,height,bar:bar.getBoundingClientRect().toJSON(),opacity:getComputedStyle(bar).opacity}
        }))
        assert.equal(rows.length,9)
        assert.deepEqual(rows.map(r=>r.now),['0','0.25','64','2','0','0.5','0.01','1',null])
        const path=root+'/'+key+'-'+time
        const frames=await capture(page,path+'.png',{frozen:true,store:root+'/frames'})
        fs.writeFileSync(path+'.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
