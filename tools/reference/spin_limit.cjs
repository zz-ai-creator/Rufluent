const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spins.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const realtime=process.argv[2]==='--realtime'
  const leaveFirst=process.argv[2]==='--leave-first'
  assert.equal(process.argv.length,realtime||leaveFirst?3:2)
  const root=fs.mkdtempSync(leaveFirst?'../../target/rust/spin-leave-web-':'../../target/rust/spin-limit-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const release of (leaveFirst?[150,600,1200]:[150,600])){
      const page=await browser.newPage({viewport:{width:272,height:512},offline:true})
      if(!realtime){
        await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
        await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
      }
      const advance=ms=>realtime?page.waitForTimeout(ms):page.clock.runFor(ms)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input',{state:'attached'})
      await page.evaluate(()=>document.fonts.ready)
      const point=async direction=>{
        const b=await page.locator('button[aria-label="Limit '+direction+'"]').boundingBox()
        return [b.x+b.width/2,b.y+b.height/2]
      }
      await page.mouse.move(...await point('down'))
      await page.mouse.down()
      await advance(301)
      await page.mouse.up()
      await advance(500)
      await page.mouse.move(...await point('up'))
      await page.evaluate(()=>{
        const start=Date.now()
        window.log=[]
        for(const type of ['mousedown','mouseup','pointerup','mouseleave']){
          document.addEventListener(type,e=>window.log.push([Date.now()-start,type,e.target.tagName,e.target.disabled]),true)
        }
        const push=window.requests.push.bind(window.requests)
        window.requests.push=r=>{window.log.push([Date.now()-start,'request',r[2]]);return push(r)}
      })
      await page.mouse.down()
      await advance(release)
      if(leaveFirst){
        const held=await page.evaluate(()=>window.requests.length)
        await page.mouse.move(6,6)
        await advance(500)
        const left=await page.evaluate(()=>window.requests.length)
        await page.mouse.up()
        await advance(500)
        const state=await page.evaluate(()=>({log:window.log,requests:window.requests}))
        const leave=state.log.find(row=>row[1]==='mouseleave'&&row[2]==='BUTTON')
        const up=state.log.find(row=>row[1]==='pointerup')
        assert.equal(leave[0],release)
        assert.equal(up[0],release+500)
        assert.equal(held,left)
        assert.equal(left,state.requests.length)
        assert.equal(held,({150:3,600:5,1200:11})[release])
        fs.writeFileSync(root+'/'+release+'.json',JSON.stringify({version,browser:browser.version(),release,held,left,leaveFirst,...state},null,2))
        console.log(release,held,left,state.requests.length)
        await page.close()
        continue
      }
      await page.mouse.up()
      await advance((realtime?2200:1200)-release)
      const before=await page.evaluate(()=>window.requests.length)
      await page.mouse.move(6,6)
      await advance(500)
      const state=await page.evaluate(()=>({log:window.log,requests:window.requests}))
      fs.writeFileSync(root+'/'+release+'.json',JSON.stringify({version,browser:browser.version(),realtime,release,before,...state},null,2))
      console.log(release,before,state.requests.length,JSON.stringify(state.log.slice(0,16)))
      const afterLeave=state.log.findIndex(row=>row[1]==='mouseleave'&&row[2]==='BUTTON')
      assert(afterLeave>=0)
      assert(!state.log.slice(afterLeave).some(row=>row[1]==='request'))
      if(!realtime)assert.equal(state.requests.length,before)
      const events=state.log.filter(row=>row[1]==='request')
      if(realtime&&release===600){
        const up=state.log.find(row=>row[1]==='pointerup')
        assert(events.length>2&&events[0][2]===4&&events.slice(1).every(row=>row[2]===5))
        assert(events.at(-1)[0]>up[0]+1000)
      }else assert.deepEqual(events.map(row=>row[2]),release===150?[4]:[4,5,5,5,5,5,5,5,5])
      assert.equal(state.log.some(row=>row[1]==='mouseup'),release===150)
      assert.equal(state.log.filter(row=>row[1]==='pointerup').length,1)
      assert.ok(state.log.some(row=>row[1]==='mouseleave'&&row[2]==='BUTTON'&&row[3]===(release===600)))
      if(!realtime)assert.equal(events.filter(row=>row[0]>release).length,release===600?6:0)
      // Reverse the requested value back to the parent's unchanged value.
      const rejected=async direction=>{
        const box=await page.locator('button[aria-label="Rejected '+direction+'"]').boundingBox()
        await page.mouse.move(box.x+box.width/2,box.y+box.height/2)
        await page.mouse.down()
      }
      await rejected('up')
      await page.mouse.up()
      await rejected('down')
      await advance(600)
      await page.mouse.up()
      await rejected('up')
      await page.mouse.up()
      const reversal=await page.evaluate(()=>window.requests.filter(r=>r[0]==='Rejected').map(r=>r[2]))
      fs.writeFileSync(root+'/reverse-'+release+'.json',JSON.stringify(reversal))
      assert.deepEqual(reversal,[3.25,3.5])
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
