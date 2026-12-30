// Committing text outside the range and stepping back to an endpoint.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spins.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/spin-bounds-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:272,height:512},deviceScaleFactor:scale,offline:true})
      await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
      await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input',{state:'attached'})
      await page.evaluate(()=>document.fonts.ready)
      const cdp=await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const points={}
      for(const label of ['Quantity','Quantity up','Quantity down']){
        const box=await page.locator('[aria-label="'+label+'"]').boundingBox()
        points[label]=[box.x+box.width/2,box.y+box.height/2]
      }
      const sample=async()=>{
        const dom=await page.evaluate(()=>{
          const input=document.querySelector('input')
          return {value:input.value,raw:input.ariaValueNow,focused:document.activeElement===input,
            disabled:Array.from(document.querySelectorAll('button')).slice(0,6).map(b=>b.disabled)}
        })
        const matches=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(
          n=>n.role?.value==='spinbutton'&&n.name?.value==='Quantity')
        assert.equal(matches.length,1)
        return {...dom,ax:matches[0].value.value,
          axText:matches[0].properties.find(p=>p.name==='valuetext').value.value}
      }
      const states=[]
      async function record(action){
        const snapshots=[]
        for(let i=0;i<5;i++){
          await page.clock.runFor(17)
          snapshots.push(await sample())
        }
        for(const snapshot of snapshots)assert.deepEqual(snapshot,snapshots[0])
        states.push({action,...snapshots[0]})
      }
      await record('start')
      for(const [draft,button] of [['9','up'],['-4','down'],['9','down'],['-4','up'],['5','down'],['0','up']]){
        await page.mouse.click(...points.Quantity)
        await page.keyboard.press('Control+a')
        await page.keyboard.type(draft)
        await record(draft)
        await page.keyboard.press('Enter')
        await record('Enter')
        await page.mouse.move(...points['Quantity '+button])
        await page.mouse.down()
        await page.clock.runFor(50)
        await page.mouse.move(6,6)
        await page.mouse.up()
        await record(button)
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',
        JSON.stringify({version,browser:browser.version(),points,states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
