// Seek the group's own Web Animations while retaining React's keyed children.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['messages.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/message-motion-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2])
    for(const motion of ['no-preference','reduce'])for(const mode of ['exit-only','both']){
      const key=[theme,scale,motion,mode].join('-'),states=[]
      const page=await browser.newPage({offline:true,viewport:{width:640,height:360},deviceScaleFactor:scale,reducedMotion:motion})
      page.setDefaultTimeout(5000)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flags=>Object.assign(window,flags),{dark:theme==='dark',groupMotion:mode})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-MessageBar')
      await settle(page)
      await page.evaluate(()=>{
        window.bars=()=>[...document.querySelectorAll('.fui-MessageBar')]
        window.offline=()=>bars().find(el=>el.textContent.includes('Offline'))
        window.initial=offline()
        window.seen=[]
        const animate=Element.prototype.animate
        Element.prototype.animate=function(frames,options){
          const a=animate.call(this,frames,options)
          if(this.matches('.fui-MessageBar')){
            a.pause()
            a.currentTime=0
            seen.push(a)
          }
          return a
        }
      })
      const duration=motion==='reduce'?1:250
      const sample=async(stage,ms)=>{
        const state=await page.evaluate(async([ms,end])=>{
          if(ms!==null)for(const a of seen){
            if(end)a.finish()
            else a.currentTime=ms
          }
          await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
          const el=offline()
          const box=node=>{
            const {x,y,width,height}=node.getBoundingClientRect()
            return {x,y,width,height}
          }
          return {count:bars().length,same:el===initial,bar:el?box(el):null,
                  boxes:bars().map(box),
                  parts:bars().flatMap(row=>[...row.querySelectorAll('.fui-MessageBarTitle,.fui-MessageBarBody,.fui-MessageBarActions,svg,button')]
                    .map(n=>({part:n.matches('button,svg')?n.tagName.toLowerCase():n.classList[0],...box(n)}))),
                  opacity:el?Number(getComputedStyle(el).opacity):null,last:box(bars().at(-1))}
        },[ms,ms===duration])
        assert.equal(state.count,state.bar?5:4)
        assert(state.bar===null||state.opacity>=0&&state.opacity<=1)
        const shot=key+'-'+states.length+'.png'
        const frames=await capture(page,root+'/'+shot,{frozen:true})
        states.push({stage,ms,...state,shot,frames})
      }
      await sample('initial',null)
      for(const stage of ['interrupt','resume','exit','add']){
        const exit=stage==='interrupt'||stage==='exit'
        const tracks=await page.evaluate(async label=>{
          window.seen=[]
          ;[...document.querySelectorAll('button')].find(el=>el.textContent===label).click()
          await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
          window.seen=seen.filter(a=>a.playState!=='idle')
          return seen.map(a=>a.effect.getTiming().duration)
        },exit?'Dismiss':'Retry')
        assert.deepEqual(tracks,Array(exit?1:mode==='both'?2:0).fill(duration))
        if(!tracks.length){await sample(stage,null);continue}
        const times=motion==='reduce'?[0]:
          process.argv.includes('--extended')&&stage!=='interrupt'?[0,50,100,125,150,200]:[0,100]
        if(stage!=='interrupt')times.push(duration)
        for(const ms of times)await sample(stage,ms)
      }
      assert.equal(states.find(s=>s.stage==='resume').same,true)
      assert.equal(states.find(s=>s.stage==='exit'&&s.ms===duration).bar,null)
      assert.equal(states.at(-1).same,false)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
