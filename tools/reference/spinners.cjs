const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spinners.jsx'],bundle:true,write:false}).outputFiles[0].text
const intermediate=process.argv.includes('--intermediate')
async function run(){
  const root=fs.mkdtempSync(intermediate?'../../target/rust/spinners-mid-web-':'../../target/rust/spinners-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const motion of ['no-preference','reduce']){
      const key=theme+'-'+scale+'-'+motion
      const page=await browser.newPage({viewport:{width:400,height:672},deviceScaleFactor:scale,reducedMotion:motion})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForFunction(()=>document.getAnimations().some(a=>a.effect.getTiming().iterations===Infinity))
      const period=motion==='reduce'?1800:1500
      const points=intermediate?[1,3,5,7].map(n=>Math.round(n*period/8)):[0,1,2,3,4].map(n=>n*period/4)
      for(const time of points){
        await page.evaluate(async t=>{
          const animations=document.getAnimations()
          for(const a of animations){a.pause();a.currentTime=t}
          await Promise.all(animations.map(a=>a.ready))
        },time)
        const rows=await page.locator('[role=progressbar]').evaluateAll(nodes=>nodes.map(el=>{
          const ring=el.querySelector('.fui-Spinner__spinner')
          const label=document.getElementById(el.getAttribute('aria-labelledby'))
          const box=node=>node.getBoundingClientRect().toJSON()
          const css=getComputedStyle(ring)
          return {label:label.textContent,root:box(el),title:box(label),ring:box(ring),
            diameter:ring.offsetWidth,stroke:css.getPropertyValue('--fui-Spinner--strokeWidth'),
            color:css.color,track:css.backgroundColor,mask:css.maskImage,font:getComputedStyle(label).font,
            transforms:[ring,ring.firstElementChild].map(node=>getComputedStyle(node).transform),
            values:['min','max','now'].map(field=>el.getAttribute('aria-value'+field))}
        }))
        assert.equal(rows.length,16)
        rows.forEach((row,i)=>{
          assert.equal(row.diameter,16+4*(i%8))
          assert.deepEqual(row.values,[null,null,null])
        })
        const path=root+'/'+key+'-'+time
        const frames=await capture(page,path+'.png',{frozen:true,store:root+'/frames'})
        fs.writeFileSync(path+'.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
