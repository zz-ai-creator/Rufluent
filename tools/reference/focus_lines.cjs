const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['focus_lines.jsx'],bundle:true,write:false}).outputFiles[0].text
const viewport = {width:368, height:408}
const names = ['Name','Files','Count','Format','Color','Notes']
async function run() {
  const root = fs.mkdtempSync('../../target/rust/focus-lines-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome'})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale, states = []
      const page = await browser.newPage({offline:true,locale:'en-US',viewport,
        deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('textarea')
      for (const name of [...names.slice(0,5),'Open Color','Notes']) {
        await page.keyboard.press('Tab')
        await settle(page)
        const data = await page.evaluate(names => {
          const fields = names.map(label => {
            const element = document.querySelector('[aria-label="'+label+'"]')
            let outer = element
            while (!outer.parentElement.classList.contains('fui-FluentProvider')) outer=outer.parentElement
            const {x,y,width,height} = outer.getBoundingClientRect()
            return {label,box:[x,y,width,height],focused:outer.contains(document.activeElement)}
          })
          return {fields,active:document.activeElement.getAttribute('aria-label')}
        }, names)
        assert.equal(data.active,name)
        assert.deepEqual(data.fields.filter(f=>f.focused).map(f=>f.label),[name === 'Open Color' ? 'Color' : name])
        const hashes = await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        states.push({...data,hashes})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,theme,scale,viewport,chrome:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
