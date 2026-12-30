const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['skeletons.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/skeletons-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const motion of ['no-preference','reduce']){
      const key=theme+'-'+scale+'-'+motion
      const page=await browser.newPage({viewport:{width:256,height:320},deviceScaleFactor:scale,reducedMotion:motion})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-SkeletonItem')
      const points=motion==='reduce'?[1,3000]:[0,250,500,750,1500,2250,3000]
      for(const time of points){
        await page.evaluate(async t=>{
          const animations=document.getAnimations()
          for(const a of animations){a.pause();a.currentTime=t}
          await Promise.all(animations.map(a=>a.ready))
        },time)
        const rows=await page.locator('[role=progressbar]').evaluateAll(nodes=>nodes.map(el=>{
          const values=['min','max','now'].map(field=>el.getAttribute('aria-value'+field))
          return {label:el.getAttribute('aria-label'),busy:el.getAttribute('aria-busy'),root:el.getBoundingClientRect().toJSON(),values}
        }))
        assert.equal(rows.length,4)
        const items=await page.locator('.fui-SkeletonItem').evaluateAll(nodes=>nodes.map(el=>{
          const css=getComputedStyle(el,'::after')
          return {box:el.getBoundingClientRect().toJSON(),base:getComputedStyle(el).backgroundColor,
            color:css.backgroundColor,image:css.backgroundImage,opacity:css.opacity,transform:css.transform,
            duration:css.animationDuration,count:css.animationIterationCount}
        }))
        assert.equal(items.length,8)
        const path=root+'/'+key+'-'+time
        const frames=await capture(page,path+'.png',{frozen:true,store:root+'/frames'})
        fs.writeFileSync(path+'.json',JSON.stringify({version,browser:browser.version(),frames,rows,items},null,2))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
