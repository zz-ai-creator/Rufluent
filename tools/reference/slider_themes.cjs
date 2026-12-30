const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['slider_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run() {
  const root = fs.mkdtempSync('../../target/rust/slider-themes-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:272,height:224}, deviceScaleFactor:scale,
        colorScheme:theme, reducedMotion:'reduce', offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input[type=range]',{state:'attached'})
      const states = []
      async function record(name, action) {
        const hashes = await capture(page,root+'/'+key+'-'+name+'.png')
        const rows = await page.locator('input').evaluateAll(inputs => inputs.map(el => {
          const box = node => {
            const {x,y,width,height} = node.getBoundingClientRect()
            return {x,y,width,height}
          }
          const rail = el.nextElementSibling
          return {label:el.getAttribute('aria-label'),value:el.valueAsNumber,
            focused:el===document.activeElement,disabled:el.disabled,root:box(el.parentElement),
            input:box(el),rail:box(rail),thumb:box(rail.nextElementSibling)}
        }))
        assert.deepEqual(rows.map(r=>r.label),['Level','Small','Locked','Nested'])
        states.push({name,action,hashes,rows})
      }
      await record('custom',null)
      for(const [key,name] of [['Tab','focus'],['Enter','standard'],['Enter','restore']]) {
        await page.keyboard.press(key)
        await record(name,{key})
      }
      assert.equal(states[1].hashes[0],states[3].hashes[0])
      assert.notEqual(states[1].hashes[0],states[2].hashes[0])
      const {x,y,width,height} = states[0].rows[0].input
      const point = [x+width/2,y+height/2]
      await page.mouse.move(...point)
      await record('hover',{pointerMove:point})
      await page.mouse.down()
      await record('press',{pointerDown:point})
      await page.mouse.up()
      await record('release',{pointerUp:point})
      await page.mouse.move(4,4)
      await record('leave',{pointerMove:[4,4]})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
      console.log(key,states.length)
    }
  } finally { await browser.close() }
}
run().catch(error => { console.error(error);process.exitCode=1 })
