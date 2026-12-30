const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['toast.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/toast-clock-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const kind of ['plain','focus','hover','pause-hover']){
      const page=await browser.newPage({viewport:{width:400,height:480},reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(mode=>{
        Object.assign(window,{live:true,timeout:1200,pauseHover:mode==='pause-hover',events:[]})
        for(const type of ['animationstart','animationend','focusin','focusout']){
          document.addEventListener(type,e=>events.push([type,e.target.localName,e.elapsedTime,performance.now()]),true)
        }
      },kind)
      await page.addScriptTag({content:code})
      await page.getByText('Notify',{exact:true}).click()
      const timer=page.locator('[data-timer-status]')
      await page.waitForSelector('[data-timer-status="running"]',{state:'attached'})
      const samples=[]
      const read=async()=>samples.push(await timer.evaluateAll(nodes=>[performance.now(),nodes.map(el=>[el.dataset.timerStatus,el.getAnimations()[0]?.currentTime])]))
      await read()
      await page.waitForTimeout(200)
      if(kind==='focus')await page.locator('[role=listitem]').focus()
      if(kind.includes('hover'))await page.mouse.move(128,415)
      await page.waitForTimeout(100)
      await read()
      await page.waitForTimeout(1100)
      await read()
      await page.mouse.move(4,4)
      await page.getByText('After',{exact:true}).focus()
      await timer.waitFor({state:'detached',timeout:4000})
      const events=await page.evaluate(()=>window.events)
      const log={version,browser:browser.version(),samples,events}
      fs.writeFileSync(root+'/'+kind+'.json',JSON.stringify(log))
      console.log(kind,JSON.stringify(samples))
      if(kind!=='plain'){
        assert.equal(samples[1][1][0][0],'paused')
        assert.equal(samples[2][1][0][0],'paused')
        assert.equal(samples[1][1][0][1],samples[2][1][0][1])
      }
      assert(events.some(([type,,duration])=>type==='animationend'&&Math.abs(duration-1.2)<.001))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
