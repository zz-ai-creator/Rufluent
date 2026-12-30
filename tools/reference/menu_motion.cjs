// Seek Fluent fade and slide animations, including a second mount.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const edges=process.argv.includes('--popover-edges')
const popover=edges||process.argv.includes('--popover')
const triggers=['Details','Status','Share','Options']
const stages=edges
  ? [...triggers.map((label,i)=>[label,i?['Escape','Tab','Enter']:['Tab','Enter']]),['reopen',['Escape','Enter']]]
  : popover
  ? [['above',['Tab','Enter']],['below',['Escape','Tab','Enter']],['reopen',['Escape','Enter']]]
  : [['root',['Tab','Enter']],['child',['s','ArrowRight']],['reopen',['Escape','ArrowRight']]]
const code = require('esbuild').buildSync({entryPoints:[edges?'popover-edges.jsx':popover?'popovers.jsx':'menus.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync(edges?'../../target/rust/popover-edge-motion-web-':popover?'../../target/rust/popover-motion-web-':'../../target/rust/menu-motion-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const motion of ['no-preference','reduce']){
      const page=await browser.newPage({viewport:popover?{width:600,height:400}:{width:400,height:320},deviceScaleFactor:scale,reducedMotion:motion})
      const key=theme+'-'+scale+'-'+motion, states=[]
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>{window.dark=d;window.nested=true},theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      await page.evaluate(isPopover=>{
        const animate=Element.prototype.animate
        window.seen=[]
        Element.prototype.animate=function(frames,options){
          const a=animate.call(this,frames,options)
          if(isPopover?this.classList.contains('fui-PopoverSurface'):this.role==='presentation'){
            a.pause()
            a.currentTime=0
            window.seen.push(a)
          }
          return a
        }
      },popover)
      const duration=motion==='reduce'?1:400
      let previous
      for(const [stage,keys] of stages){
        await page.evaluate(()=>window.seen.length=0)
        for(const k of keys){
          await page.keyboard.press(k)
          if(popover&&k==='Escape'){
            await page.waitForFunction(()=>!document.querySelector('.fui-PopoverSurface'))
            await settle(page)
            assert.equal(await page.evaluate(()=>document.activeElement.textContent),edges?previous:stage==='below'?'Details':'Status')
          }
        }
        if(edges&&stage!=='reopen') previous=stage
        await page.waitForFunction(()=>window.seen.length===2)
        // Settle independent trigger colour transitions before sampling the panel.
        await page.evaluate(async()=>{
          const rest=document.getAnimations().filter(a=>!seen.includes(a))
          await Promise.allSettled(rest.map(a=>a.finished))
        })
        const timing=await page.evaluate(()=>seen.map(a=>a.effect.getTiming()))
        for(const t of timing){
          assert.equal(t.duration,duration)
          assert.equal(t.easing.replaceAll(' ',''),'cubic-bezier(0,0,0,1)')
        }
        for(const ms of duration===1?[0,1]:[0,50,100,200,300,400]){
          const metrics=await page.evaluate(async t=>{
            for(const a of seen) a.currentTime=t
            await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))
            const panel=seen[0].effect.target
            const {x,y,width,height}=panel.getBoundingClientRect()
            const css=getComputedStyle(panel)
            return {x,y,width,height,opacity:Number(css.opacity),translate:css.translate,focus:document.activeElement.textContent}
          },ms)
          assert.equal(metrics.focus,popover?'Review':stage==='root'?'Copy':'Mail')
          if(edges){
            const actual=await page.evaluate(()=>{
              const panel=seen[0].effect.target
              const arrow=panel.firstElementChild.getBoundingClientRect()
              return {label:panel.getAttribute('aria-label'),placement:panel.dataset.popperPlacement,
                arrow:[arrow.x,arrow.y,arrow.width,arrow.height]}
            })
            assert.equal(actual.label,previous+' panel')
            assert.equal(actual.placement,['bottom','top-start','left-start','left-start'][triggers.indexOf(previous)])
            assert.ok(actual.arrow[2]>0)
            Object.assign(metrics,actual)
          }
          const frames=await capture(page,root+'/'+key+'-'+stage+'-'+ms+'.png',{frozen:true,store:root+'/frames'})
          states.push({stage,keys,ms,timing,metrics,frames})
        }
        await page.evaluate(()=>{for(const a of seen)a.finish()})
        await settle(page)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      console.log(key,states.length)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
