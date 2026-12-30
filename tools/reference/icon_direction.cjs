const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints: ['icon_direction.jsx'], bundle: true, write: false,
}).outputFiles[0].text

// A changing frame invalidates all five samples. Retry without switching direction.
// capture keeps each unsuccessful set in the frame store.
async function stable(page, path) {
  for (let attempt=1; ; attempt++) {
    try {
      return await capture(page, path, {caret:'initial'})
    } catch (error) {
      if (attempt === 8 || !error.message.startsWith('Unstable Web capture:')) throw error
    }
  }
}

async function run() {
  const root = fs.mkdtempSync('../../target/rust/icon-direction-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      for (let attempt=1; attempt<=3; attempt++) {
        const page = await browser.newPage({
          offline:true, viewport:{width:760,height:700}, deviceScaleFactor:scale, reducedMotion:'reduce',
        })
        try {
          await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
          await page.evaluate(dark=>window.dark=dark, theme==='dark')
          await page.addScriptTag({content:code})
          await page.waitForSelector('[data-column] button')
          const states = []
          for (const direction of ['ltr','rtl','ltr']) {
            if (states.length) await page.getByRole('button',{name:'Reverse',exact:true}).evaluate(b=>b.click())
            await page.waitForFunction(d=>document.querySelector('.fui-FluentProvider').dir===d,direction)
            const hashes = await stable(page, root+'/'+key+'-'+states.length+'.png')
            const groups = await page.locator('[data-column]').evaluateAll(cols=>{
              function box(el) {
                const {x,y,width,height} = el.getBoundingClientRect()
                return {x,y,width,height}
              }
              return cols.map(col=>Array.from(col.querySelectorAll('button'),b=>{
                const css = getComputedStyle(b)
                const icon = b.querySelector('svg')
                const text = Array.from(b.childNodes).find(n=>n.nodeType===Node.TEXT_NODE)
                const range = document.createRange()
                if (text) range.selectNodeContents(text)
                const font = {fontSize:parseFloat(css.fontSize),fontWeight:+css.fontWeight,lineHeight:parseFloat(css.lineHeight)}
                return {box:box(b),name:b.getAttribute('aria-label'),label:b.textContent,dir:css.direction,
                  disabled:b.disabled,icon:icon?box(icon):null,text:text?box(range):null,font}
              }))
            })
            assert.equal(groups.length,3)
            for (const [j,group] of groups.entries()) {
              assert.equal(group.length,13)
              for (const row of group) {
                assert.equal(row.dir,[direction,'ltr','rtl'][j])
                assert.ok(row.name && row.box.y+row.box.height+4<=700)
                assert.equal(Boolean(row.text),Boolean(row.label))
              }
            }
            states.push({direction,hashes,groups})
          }
          assert.deepEqual(states[0].groups,states[2].groups)
          fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
          break
        } catch (error) {
          if (attempt === 3 || !error.message.startsWith('Unstable Web capture:')) throw error
          console.warn(key, attempt, error.message)
        } finally {
          await page.close()
        }
      }
    }
  } finally {
    await browser.close()
  }
}
run().catch(error=>{console.error(error);process.exitCode=1})
