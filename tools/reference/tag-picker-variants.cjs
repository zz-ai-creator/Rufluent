const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require(path.resolve('stable.cjs'))
const version = require(path.resolve('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({
  stdin:{contents:fs.readFileSync(path.join(__dirname,'tag-picker-variants.jsx'),'utf8'),
    resolveDir:process.cwd(), loader:'jsx'}, bundle:true, write:false,
}).outputFiles[0].text

async function inspect(page) {
  return page.locator('.fui-TagPickerControl').evaluateAll(nodes=>nodes.map(el=>{
    const box = node=>{
      const {x,y,width,height} = node.getBoundingClientRect()
      return {x,y,width,height}
    }
    const editor = el.querySelector('[role=combobox]')
    const css = getComputedStyle(editor)
    const icon = el.querySelector('.fui-TagPickerControl__expandIcon svg')
    const tags = [...el.querySelectorAll('.fui-Tag')].map(box)
    return {name:editor.getAttribute('aria-label'), type:editor.localName, box:box(el),
      editor:box(editor), icon:box(icon), expand:box(icon.closest('.fui-TagPickerControl__expandIcon')), tags, focused:editor===document.activeElement,
      font:{fontSize:parseFloat(css.fontSize),fontWeight:+css.fontWeight,lineHeight:parseFloat(css.lineHeight)}}
  }))
}
async function main() {
  const root = fs.mkdtempSync('../../target/rust/tag-picker-variants-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true, viewport:{width:932,height:400},
        deviceScaleFactor:scale, reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-TagPickerControl')
      const phases = {}
      for (const [id,action] of [['input'],['tags','Toggle tags'],['hidden','Switch editor'],
          ['button','Toggle tags'],['hover','hover'],['filled','filled'],['focus','focus'],['lighter','lighter'],['restore','Switch editor']]) {
        if (action==='hover') await page.mouse.move(80,90)
        else if (action==='filled') await page.mouse.move(680,260)
        else if (action==='lighter') await page.getByRole('combobox',{name:'extra-large filled-lighter',exact:true}).focus()
        else if (action==='focus') await page.getByRole('combobox',{name:'large underline',exact:true}).focus()
        else if (action) {
          await page.mouse.move(1,1)
          await page.getByRole('button',{name:action,exact:true}).evaluate(el=>el.click())
        }
        await settle(page)
        const frames=await capture(page,root+'/'+key+'-'+id+'.png',{store:root+'/frames'})
        const rows=await inspect(page)
        assert.equal(rows.length,12)
        phases[id]={rows,frames}
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),theme,scale,phases},null,2))
      console.log(key)
      await page.close()
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
