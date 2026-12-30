const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {chromium} = require('playwright-core')
const {capture, settle} = require(path.resolve('stable.cjs'))
const version = require(path.resolve('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  stdin:{contents:fs.readFileSync(path.join(__dirname,'gallery-compound.jsx'),'utf8'),
    resolveDir:process.cwd(), loader:'jsx'}, bundle:true, write:false,
}).outputFiles[0].text

async function main() {
  const root = fs.mkdtempSync('../../target/rust/gallery-compound-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:562,height:88},
        reducedMotion:'reduce',deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#row button')
      await settle(page)
      const frames = await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      const layout = await page.locator('#row').evaluate(row=>{
        function box(e) {
          const {x,y,width,height} = e.getBoundingClientRect()
          return {x,y,width,height}
        }
        const buttons = Array.from(row.querySelectorAll('.fui-CompoundButton'),el=>{
          const content = el.querySelector('.fui-CompoundButton__contentContainer')
          const detail = el.querySelector('.fui-CompoundButton__secondaryContent')
          const svg = el.querySelector('svg')
          return {box:box(el),icon:svg && box(svg),content:box(content),detail:box(detail),
            title:content.firstChild.textContent,subtitle:detail.textContent,
            disabled:el.getAttribute('aria-disabled')==='true'}
        })
        return {row:box(row),buttons}
      })
      assert.equal(layout.buttons.length,2)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({
        theme,scale,version,browser:browser.version(),layout,frames},null,2))
      console.log(key,JSON.stringify(layout.buttons.map(b=>b.box)))
      await page.close()
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
