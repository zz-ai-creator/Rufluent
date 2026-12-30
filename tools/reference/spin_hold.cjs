const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spins.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/spin-hold-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    let baseline
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:272,height:512},deviceScaleFactor:scale})
      const pointerClock=process.argv.includes('--pointer-clock')
      if(pointerClock){
        await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
        await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
      }
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input',{state:'attached'})
      await page.evaluate(()=>document.fonts.ready)
      const cdp=await page.context().newCDPSession(page)
      if(!pointerClock) await cdp.send('Emulation.setVirtualTimePolicy',{policy:'pause'})
      async function advance(budget){
        if(pointerClock) return page.clock.runFor(budget)
        const done=new Promise(resolve=>cdp.once('Emulation.virtualTimeBudgetExpired',resolve))
        await cdp.send('Emulation.setVirtualTimePolicy',{policy:'advance',budget})
        await done
      }
      const timeout=setTimeout(()=>browser.close(),15000)
      const rows=[]
      async function snapshot(action,label){
        const state=await page.evaluate(label=>{
          const input=document.querySelector('input[aria-label="'+label+'"]')
          return {value:input.value,now:input.ariaValueNow,requests:window.requests.slice()}
        },label)

        rows.push({action,label,...state})
      }
      async function press(label,direction,times,leave=false){
        const box=await page.evaluate(name=>document.querySelector('button[aria-label="'+name+'"]').getBoundingClientRect().toJSON(),label+' '+direction)
        const point=[box.x+box.width/2,box.y+box.height/2]
        await page.mouse.move(...point)
        await page.mouse.down()
        await snapshot({pointerDown:point},label)
        let elapsed=0
        for(const time of times){
          const delta=time-elapsed
          await advance(delta)
          await snapshot({advanceMs:delta},label)
          elapsed=time
        }
        if(leave){
          await page.mouse.move(6,6)
          await snapshot({pointerMove:[6,6]},label)
          await advance(500)
          await snapshot({advanceMs:500},label)
        }
        await page.mouse.up()
        await snapshot({pointerUp:leave?[6,6]:point},label)
        await advance(500)
        await snapshot({advanceMs:500},label)
      }
      await press('Quantity','up',[299,301,533,535,715,717,857,859,968,970,1054,1058])
      await press('Quantity','down',[299,301],pointerClock)
      await press('Rejected','up',[299,301,533,535])
      await press('Limit','up',[600])
      await press('Read only','down',[600])
      await press('Disabled','up',[600])
      await press('Limit','down',[299,301])
      await press('Limit','up',[299,301,600])
      await press('Rejected','up',[150])
      assert.deepEqual(rows.filter(r=>r.label==='Limit').map(r=>r.value),
        ['5','5','5','5','4','4','3','3','3','4','4','5','5','5','5'])
      const path=root+'/'+theme+'-'+scale+'.json'
      fs.writeFileSync(path,JSON.stringify({version,browser:browser.version(),pointerClock,rows},null,2))
      if(baseline) assert.deepEqual(rows,baseline)
      else baseline=rows
      console.log(theme,scale,rows.length,rows.at(-1).requests.length,rows.at(-1).requests.at(-1))
      clearTimeout(timeout)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
