// Keep this focus check separate from the timed production workload.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['performance.jsx'], bundle:true, minify:true, write:false,
  define:{'process.env.NODE_ENV':'"production"'}
}).outputFiles[0].text

async function run() {
  const root = '../../target/performance/focus'
  fs.mkdirSync(root, {recursive:true})
  const browser = await chromium.launch({channel:'chrome', headless:true})
  const report = {version, browser:browser.version(), frames:{}}
  try {
    const page = await browser.newPage({viewport:{width:800,height:600},deviceScaleFactor:1})
    await page.setContent('<body style="margin:0"><main></main></body>')
    await page.addScriptTag({content:code})
    const rows = page.locator('#list button')
    await page.getByLabel('Search').fill('a')
    await page.evaluate(()=>document.fonts.ready)
    assert.equal(await rows.count(),100)
    for (const [frame,index,text] of [['batch',0,'Item 001'],['recovery',99,'Row 100']]) {
      const row = rows.nth(index)
      await row.click()
      // CLI named activation does not leave a pointer over the target.
      await page.mouse.move(1,1)
      await page.getByRole('button',{name:text,exact:true}).waitFor()
      const hashes = await capture(page,root+'/'+frame+'.png')
      const state = await row.evaluate(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        return {x,y,width,height, focused:document.activeElement===el, hover:el.matches(':hover'),
          fluent:el.hasAttribute('data-fui-focus-visible'),border:getComputedStyle(el).borderTopColor}
      })
      report.frames[frame] = {hashes,state}
      assert.equal(state.focused,true)
      assert.equal(state.hover,false)
      assert.equal(state.fluent,false)
    }
    fs.writeFileSync(root+'/web.json',JSON.stringify(report,null,2))
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error);process.exitCode=1})
