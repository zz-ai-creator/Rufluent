// Pause the real InlineDrawer Web Animations at creation.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['drawers.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/drawer-motion-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2])for(const motion of ['no-preference','reduce']){
      const key=theme+'-'+scale+'-'+motion,states=[]
      const page=await browser.newPage({viewport:{width:1040,height:640},deviceScaleFactor:scale,reducedMotion:motion})
      page.setDefaultTimeout(5000)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.evaluate(()=>{
        const animate=Element.prototype.animate
        window.seen=[]
        Element.prototype.animate=function(frames,options){
          const a=animate.call(this,frames,options)
          if(this.matches('.fui-InlineDrawer')){
            a.pause()
            a.currentTime=0
            window.seen.push(a)
          }
          return a
        }
      })
      for(const stage of ['enter','exit','reopen']){
        await page.evaluate(()=>{window.seen=[]})
        const clickAt=stage==='exit'?[255,64]:stage==='reopen'?[72,40]:null
        if(clickAt)await page.mouse.click(...clickAt)
        else await page.evaluate(()=>window.sample('start',{}))
        await page.waitForFunction(()=>seen.filter(a=>a.playState!=='idle').length===1)
        const timing=await page.evaluate(async()=>{
          window.seen=seen.filter(a=>a.playState!=='idle')
          await Promise.allSettled(document.getAnimations().filter(a=>!seen.includes(a)).map(a=>a.finished))
          await Promise.all(seen.map(a=>a.ready))
          return seen.map(a=>({part:a.effect.target.classList[0],timing:a.effect.getTiming(),frames:a.effect.getKeyframes()}))
        })
        for(const a of timing)assert.equal(a.timing.duration,motion==='reduce'?1:250)
        for(const ms of motion==='reduce'?[0,1]:[0,50,125,200,250]){
          if(ms===timing[0].timing.duration){
            await page.evaluate(()=>seen.forEach(a=>a.finish()))
            if(stage==='exit')await page.waitForFunction(()=>!document.querySelector('.fui-InlineDrawer'))
            await settle(page)
          }else{
            await page.evaluate(t=>{for(const a of seen)a.currentTime=t},ms)
          }
          const metrics=await page.evaluate(()=>{
            const panel=document.querySelector('.fui-InlineDrawer')
            if(!panel)return null
            const {x,y,width,height}=panel.getBoundingClientRect()
            return {x,y,width,height,opacity:Number(getComputedStyle(panel).opacity)}
          })
          const file=root+'/'+key+'-'+stage+'-'+ms+'.png'
          const hashes=await capture(page,file,{frozen:true,store:root+'/frames'})
          states.push({stage,ms,metrics,timing,hashes,clickAt})
        }
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      }
      console.log(key,states.length)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
