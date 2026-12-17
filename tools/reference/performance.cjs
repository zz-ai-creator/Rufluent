// Local production bundle. Timings include automation round trips unless explicitly page-local.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {performance}=require('node:perf_hooks')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['performance.jsx'],bundle:true,minify:true,
  define:{'process.env.NODE_ENV':'"production"'},write:false}).outputFiles[0].text
const full=process.argv[2]==='full'
async function run(){
  const clock=()=>performance.now()
  const start=clock()
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={full,version,browser:browser.version(),launchMs:clock()-start,runs:[]}
  try{
    const context=await browser.newContext({viewport:{width:800,height:600},deviceScaleFactor:1})
    for(let trial=0;trial<4;trial++){
      const t=clock()
      const page=await context.newPage()
      const frames=()=>page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#list button:nth-child(1)')
      await page.evaluate(()=>document.fonts.ready)
      await frames()
      const out={start:trial?'warm':'first',pageReadyMs:clock()-t}
      const geometry=await page.evaluate(()=>{
        const list=document.querySelector('#list')
        return [list.offsetTop,list.clientHeight,list.scrollHeight,list.children.length,
          [...list.querySelectorAll('button')].every((b,i)=>b.offsetHeight===32 && b.innerText==='Row '+String(i+1).padStart(3,'0'))]
      })
      assert.deepEqual(geometry,[32,568,3200,100,true])
      const session=await context.newCDPSession(page)
      await session.send('Performance.enable')
      async function metrics(){
        const {metrics}=await session.send('Performance.getMetrics')
        return Object.fromEntries(metrics.filter(m=>['TaskDuration','JSHeapUsedSize','Nodes','LayoutCount'].includes(m.name)).map(m=>[m.name,m.value]))
      }
      out.idleStart=await metrics()
      await page.waitForTimeout(1000)
      out.idleEnd=await metrics()
      async function measure(fn){
        const tick=clock()
        await fn()
        await frames()
        return clock()-tick
      }
      out.scrollMs=[]
      const down=full?[...Array(82).fill(32),8]:Array(10).fill(160)
      let offset=0
      for(const delta of [...down,...down.slice().reverse().map(v=>-v)]){
        out.scrollMs.push(await measure(()=>page.evaluate(d=>document.querySelector('#list').scrollBy(0,d),delta)))
        offset+=delta
        assert.equal(await page.locator('#list').evaluate(el=>el.scrollTop),offset)
      }
      await page.locator('input').focus()
      out.editMs=[]
      const text=full?'a'.repeat(100):'abcdefghij'
      for(const char of text)out.editMs.push(await measure(()=>page.keyboard.press(char)))
      assert.equal(await page.locator('input').inputValue(),text)
      await page.mouse.move(400,48)
      const labels=prefix=>Array.from({length:100},(_,i)=>prefix+' '+String(i+1).padStart(3,'0'))
      const batches=[]
      for(let i=0;i<(full?100:1);i++){
        batches.push(await measure(()=>page.mouse.click(400,48)))
        assert.deepEqual(await page.locator('button').allInnerTexts(),labels(i%2?'Row':'Item'))
      }
      out.batchMs=full?batches:batches[0]
      await page.locator('#list').evaluate(el=>el.scrollTop=el.scrollHeight)
      await frames()
      assert.equal(await page.locator('#list').evaluate(el=>el.scrollTop),2632)
      await page.mouse.move(400,584)
      out.blockMs=await measure(()=>page.mouse.click(400,584))
      assert.deepEqual(await page.locator('button').allInnerTexts(),labels(full?'Item':'Row'))
      out.end=await metrics()
      report.runs.push(out)
      await page.close()
    }
    fs.writeFileSync(full?'../../catalog/performance-full-react.json':'../../catalog/performance-react.json',JSON.stringify(report,null,2)+'\n')
    console.table(report.runs.map(({start,pageReadyMs,blockMs})=>({start,pageReadyMs,blockMs})))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
