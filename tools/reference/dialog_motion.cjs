// Seek the live Fluent animations on both surfaces and backdrops.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['dialogs.jsx'],bundle:true,write:false}).outputFiles[0].text

const probe=process.argv[2]
assert([undefined,'--layers','--layers-reverse'].includes(probe) && process.argv.length<=3)
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync(probe?'../../target/rust/dialog-layers-':'../../target/rust/dialog-motion-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2])for(const motion of ['no-preference','reduce']){
      if(probe && motion==='reduce')continue
      const key=theme+'-'+scale+'-'+motion,states=[]
      const page=await browser.newPage({viewport:{width:800,height:520},deviceScaleFactor:scale,reducedMotion:motion})
      page.setDefaultTimeout(5000)
      const cdp=probe && await page.context().newCDPSession(page)
      let layers=[]
      if(cdp){
        cdp.on('LayerTree.layerTreeDidChange',event=>{if(event.layers)layers=event.layers})
        await cdp.send('LayerTree.enable')
      }
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await page.keyboard.press('Tab')
      await settle(page)
      await page.evaluate(()=>{
        const animate=Element.prototype.animate
        window.seen=[]
        Element.prototype.animate=function(frames,options){
          const a=animate.call(this,frames,options)
          if(this.matches('.fui-DialogSurface,.fui-DialogSurface__backdrop')){
            a.pause()
            a.currentTime=0
            window.seen.push(a)
          }
          return a
        }
      })
      for(const stage of probe?['enter']:['enter','exit','reopen']){
        await page.evaluate(()=>{window.seen=[]})
        await page.keyboard.press(stage==='exit'?'Escape':'Enter')
        await page.waitForFunction(()=>seen.filter(a=>a.playState!=='idle').length===3)
        const timing=await page.evaluate(async()=>{
          window.seen=seen.filter(a=>a.playState!=='idle')
          await Promise.allSettled(document.getAnimations().filter(a=>!seen.includes(a)).map(a=>a.finished))
          return seen.map(a=>({part:a.effect.target.classList[0],timing:a.effect.getTiming(),frames:a.effect.getKeyframes()}))
        })
        for(const a of timing)assert.equal(a.timing.duration,motion==='reduce'?1:250)
        const times=motion==='reduce'?[0,1]:[0,50,125,200,250]
        if(probe==='--layers-reverse')times.reverse()
        for(const ms of times){
          const metrics=await page.evaluate(async t=>{
            for(const a of seen)a.currentTime=t
            await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))
            const el=document.querySelector('.fui-DialogSurface')
            const overlay=document.querySelector('.fui-DialogSurface__backdrop')
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height,opacity:Number(getComputedStyle(el).opacity),
              backdrop:Number(getComputedStyle(overlay).opacity),focus:document.activeElement.textContent}
          },ms)
          const file=root+'/'+key+'-'+stage+'-'+ms+'.png'
          const hashes=await capture(page,file,{frozen:true,store:root+'/frames'})
          const state={stage,ms,metrics,timing,hashes}
          if(cdp){
            state.layers=[]
            for(const layer of layers.filter(l=>l.drawsContent)){
              const reasons=await cdp.send('LayerTree.compositingReasons',{layerId:layer.layerId})
              state.layers.push({layer,reasons})
            }
          }
          states.push(state)
        }
        await page.evaluate(()=>seen.forEach(a=>a.finish()))
        if(stage==='exit')await page.waitForFunction(()=>!document.querySelector('.fui-DialogSurface'))
        await settle(page)
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      }
      console.log(key,states.length)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
