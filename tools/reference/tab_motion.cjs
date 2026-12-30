const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tabs.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tab-motion-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:400,height:320},deviceScaleFactor:scale,reducedMotion:'no-preference'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>{
        window.dark=dark
        window.motion=true
        document.addEventListener('transitionrun',e=>{
          if(e.pseudoElement!=='::after'||e.propertyName!=='transform')return
          const effect=document.getAnimations().find(a=>a.effect.target===e.target&&
            a.effect.pseudoElement===e.pseudoElement&&a.transitionProperty===e.propertyName)
          effect.pause()
          window.slide=effect
        })
      },theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=tab]')
      await settle(page)
      for(const index of [2,0,7,6]){
        const target=page.getByRole('tab').nth(index)
        const box=await target.boundingBox()
        const point=[Math.floor(box.x+box.width/2),Math.floor(box.y+box.height/2)]
        await page.mouse.click(...point)
        await page.waitForFunction(()=>window.slide?.playState==='paused',null,{timeout:4000})
        await page.evaluate(async()=>{
          await window.slide.ready
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
        })
        const transition=await page.evaluate(()=>{
          const effect=window.slide.effect
          const {duration,easing}=effect.getTiming()
          const {x,y,width,height}=effect.target.parentElement.getBoundingClientRect()
          return {duration,easing,list:[x,y,width,height],frames:effect.getKeyframes().map(k=>k.transform)}
        })
        assert.equal(transition.duration,300)
        assert.equal(transition.easing,'cubic-bezier(0.1, 0.9, 0.2, 1)')
        for(const time of [0,50,100,150,225,300]){
          const geometry=await page.evaluate(time=>{
            window.slide.currentTime=time
            const el=window.slide.effect.target,style=getComputedStyle(el,'::after')
            const matrix=new DOMMatrix(style.transform)
            return {value:el.value,selected:el.getAttribute('aria-selected'),
              matrix:[matrix.a,matrix.d,matrix.e,matrix.f],origin:style.transformOrigin}
          },time)
          assert.equal(geometry.selected,'true')
          assert.equal(geometry.value,['Files','Home','Weekly','Daily'][[2,0,7,6].indexOf(index)])
          // Let Chrome finish changing the raster scale of a newly promoted layer.
          // The paused transition clock stays at zero during this wait.
          if(time===0)await page.waitForTimeout(500)
          assert.equal(await page.evaluate(()=>window.slide.currentTime),time)
          // Commit the seek before the five measured samples, including compositor promotion.
          await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
          const hashes=await capture(page,root+'/'+key+'-'+index+'-'+time+'.png',{frozen:true})
          states.push({index,point,time,transition,geometry,hashes})
        }
        await page.evaluate(()=>{window.slide.finish();window.slide=null})
        await settle(page)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states}))
      await page.close()
      console.log(key,states.length)
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
