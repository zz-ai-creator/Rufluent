const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['presence.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/presence-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({viewport:{width:352,height:552},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-PresenceBadge')
      await settle(page)
      for(const state of ['rest','away','back']){
        if(state!=='rest'){
          if(state==='away')await page.keyboard.press('Tab')
          assert.equal(await page.evaluate(()=>document.activeElement.textContent),'Change status')
          await page.keyboard.press(state==='away'?'Space':'Enter')
        }
        const frames=await capture(page,root+'/'+key+'-'+state+'.png',{store:root+'/frames'})
        const rows=await page.locator('.fui-PresenceBadge').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const {backgroundColor,color,backgroundClip}=getComputedStyle(el)
          const svg=el.querySelector('svg')
          return {x,y,width,height,backgroundColor,color,backgroundClip,
            name:el.getAttribute('aria-label'),role:el.getAttribute('role'),
            viewBox:svg.getAttribute('viewBox'),paths:[...svg.querySelectorAll('path')].map(p=>p.getAttribute('d'))}
        }))
        assert.equal(rows.length,99)
        assert(rows.every(row=>row.role==='img'&&row.name&&row.paths.length))
        states[state]={rows,frames}
      }
      assert.deepEqual(states.rest.rows,states.back.rows)
      assert.equal(states.away.rows[97].width,28)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      console.log(key,states.rest.rows.length)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
