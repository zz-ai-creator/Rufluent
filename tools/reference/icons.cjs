const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const iconsVersion=require('./node_modules/@fluentui/react-icons/package.json').version
assert.equal(iconsVersion,'2.0.344')
const code=require('esbuild').buildSync({entryPoints:['icons.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/icons-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({viewport:{width:288,height:144},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Icon')
      await settle(page)
      for(const state of ['rest','changed','back']){
        if(state!=='rest'){
          if(state==='changed')await page.keyboard.press('Tab')
          assert.equal(await page.evaluate(()=>document.activeElement.textContent),'Change icon')
          await page.keyboard.press(state==='changed'?'Space':'Enter')
        }
        const frames=await capture(page,root+'/'+key+'-'+state+'.png',{store:root+'/frames'})
        const rows=await page.locator('.fui-Icon').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          return {x,y,width,height,fill:getComputedStyle(el).fill,
            name:el.getAttribute('aria-label'),role:el.getAttribute('role'),
            hidden:el.getAttribute('aria-hidden')==='true',path:el.querySelector('path').getAttribute('d')}
        }))
        assert.equal(rows.length,6)
        assert.deepEqual(rows.map(r=>r.name),[null,'More','Expand',null,'Default',state==='changed'?null:'Dynamic'])
        assert(rows.every(r=>r.name?r.role==='img'&&!r.hidden:r.hidden&&!r.role))
        states[state]={rows,frames}
      }
      assert.deepEqual(states.rest.rows,states.back.rows)
      assert.equal(states.changed.rows[5].width,32)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,iconsVersion,browser:browser.version(),states},null,2))
      console.log(key,states.rest.rows.length)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
