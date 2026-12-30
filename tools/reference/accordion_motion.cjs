const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['accordion.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/accordion-motion-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2])for(const mode of ['reduce','no-preference']){
      const key=[theme,scale,mode].join('-'),states=[]
      const page=await browser.newPage({viewport:{width:360,height:480},deviceScaleFactor:scale,reducedMotion:mode})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>{
        window.dark=d
        const animate=Element.prototype.animate
        window.effects=[]
        Element.prototype.animate=function(...args){
          const animation=animate.apply(this,args)
          if(this.classList.contains('fui-AccordionPanel')){
            animation.pause()
            window.effects.push(animation)
          }
          return animation
        }
      },theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const phase of ['open','close']){
        await page.evaluate(()=>{
          window.effects=[]
          document.querySelectorAll('button')[3].click()
        })
        await page.waitForFunction(()=>window.effects.length===3,null,{timeout:4000})
        const tracks=await page.evaluate(async()=>{
          await Promise.all(window.effects.map(a=>a.ready))
          window.arrows=document.getAnimations().filter(a=>a.transitionProperty==='transform')
          for(const a of window.arrows)a.pause()
          return window.effects.map(a=>({timing:a.effect.getTiming(),frames:a.effect.getKeyframes()}))
        })
        assert(tracks.every(t=>t.timing.duration===(mode==='reduce'?1:200)))
        assert(tracks.some(t=>'maxHeight' in t.frames[0]))
        assert(tracks.some(t=>'opacity' in t.frames[0]))
        for(const ms of [0,1,50,100,150,200]){
          const result=await page.evaluate(async ms=>{
            const target=window.effects[0].effect.target
            for(const a of [...window.effects,...window.arrows])a.currentTime=Math.min(a.effect.getTiming().duration,ms)
            await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
            const s=getComputedStyle(target)
            return {height:target.getBoundingClientRect().height,opacity:+s.opacity,inert:target.inert,
              nextY:document.querySelectorAll('button')[4].getBoundingClientRect().top,
              arrow:getComputedStyle(document.querySelectorAll('button')[3].querySelector('svg')).transform}
          },ms)
          assert.equal(result.inert,phase==='close')
          const hashes=await capture(page,root+'/'+key+'-'+phase+'-'+ms+'.png',{frozen:true})
          states.push({phase,ms,...result,hashes,...(ms===0?{tracks}:{})})
        }
        await page.evaluate(()=>[...window.effects,...window.arrows].forEach(a=>a.finish()))
        await settle(page)
        assert.equal(await page.getByText('News details',{exact:true}).count(),phase==='open'?1:0)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      console.log(key,states.map(s=>s.height).join(','))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
