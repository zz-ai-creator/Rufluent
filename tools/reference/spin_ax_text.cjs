const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const assert=require('node:assert/strict')
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const root=fs.mkdtempSync('../../target/rust/spin-text-ax-')
    console.log(root)
    const results=[]
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,colorScheme:theme,deviceScaleFactor:scale})
      await page.setContent('<input role="spinbutton" aria-label="Quantity" aria-valuemin="3" aria-valuemax="7" aria-valuetext="Pending"><button>Done</button>')
      const cdp=await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const states=[]
      for(const [value,raw] of [['',null],['Pending',null],['4 kg','4'],['4 kg','5'],['4 kg','4 kg'],['6','6'],['',''],['','6'],['Invalid','abc'],['7','9']]){
        await page.locator('input').evaluate((el,[value,raw])=>{
          el.value=value
          el.ariaValueNow=raw
        },[value,raw])
        for(const focus of [false,true]){
          await page.locator(focus?'input':'button').focus()
          await settle(page)
          const [spin]=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>n.role?.value==='spinbutton')
          const dom=await page.locator('input').evaluate(el=>({value:el.value,text:el.ariaValueText,raw:el.ariaValueNow}))
          assert.deepEqual(dom,{value,text:'Pending',raw})
          const ax=spin.value?.value
          const axText=spin.properties.find(p=>p.name==='valuetext')?.value.value
          const numeric=Number(raw)
          const bounded=Math.max(3,Math.min(7,Number.isFinite(numeric)?numeric:0))
          assert.equal(ax,raw===null?0:bounded)
          assert.equal(axText,value)
          states.push({focus,...dom,ax,axText})
        }
      }
      assert.equal(states.length,20)
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({browser:browser.version(),states},null,2))
      results.push(states)
      await page.close()
    }
    for(const rows of results)assert.deepEqual(rows,results[0])
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
