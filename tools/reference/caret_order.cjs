const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const outline = require('./caret_outline.json')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({
  entryPoints:['inputs.jsx'], bundle:true, minify:true, write:false,
}).outputFiles[0].text

async function sample(browser, root, multiline, scale, dark) {
  const key = [multiline ? 'textareas' : 'inputs', dark ? 'dark' : 'light', scale].join('-')
  const page = await browser.newPage({
    viewport:{width:720,height:multiline ? 660 : 560},
    deviceScaleFactor:scale, reducedMotion:'reduce', offline:true,
  })
  await page.setContent('<!doctype html><body style="margin:0">')
  await page.evaluate(v=>Object.assign(window,v), {multiline,dark})
  await page.addScriptTag({content:code})
  await page.waitForSelector(multiline ? 'textarea' : 'input')
  await page.keyboard.press('Tab')
  await page.keyboard.type('A')
  if (multiline) await page.keyboard.press('Enter')
  await page.keyboard.type('B')
  await page.keyboard.press('Tab')
  await page.keyboard.type('x')
  await page.keyboard.press('Tab')
  const clicks = []
  for (const label of multiline ? ['Normal4','Normal7','Normal9'] : ['Normal5','Normal9','Normal11']) {
    const node = page.getByLabel(label,{exact:true})
    const {x,y,width,height} = await node.boundingBox()
    const point = [Math.round(x+width/2),Math.round(y+height/2)]
    clicks.push({label,point})
    await page.mouse.click(...point)
    await page.keyboard.type('F')
  }
  await page.setViewportSize({width:720,height:760})
  const states = []
  for (const reverse of [false,true]) {
    for (const gap of [20,35,55,100]) {
      const data = await page.evaluate(({reverse,gap})=>{
        document.querySelector('#extra')?.remove()
        const a = document.querySelector('output')
        const b = a.cloneNode(true)
        b.id = 'extra'
        const top = window.multiline ? 618 : 532
        Object.assign(a.style,{top:top+15+'px',bottom:'auto'})
        Object.assign(b.style,{top:top+gap+'px',bottom:'auto',left:'280px'})
        if (reverse) a.before(b)
        else a.after(b)
        const active = document.activeElement
        const labels = Array.from(document.querySelectorAll('output'),el=>{
          const {x,y,width,height} = el.getBoundingClientRect()
          return {text:el.textContent,bounds:[x,y,width,height]}
        })
        return {focus:active.getAttribute('aria-label'),selection:[active.selectionStart,active.selectionEnd],labels}
      },{reverse,gap})
      const editors = await page.evaluate(() => Array.from(
        document.querySelectorAll(window.multiline ? 'textarea' : 'input')
      ).slice(0,12).map(el => {
        const root = el.parentElement
        const {x,y,width,height} = root.getBoundingClientRect()
        return [el.getAttribute('aria-label'),x,y,width,height,getComputedStyle(root).borderRadius]
      }))
      const rows = outline[multiline ? 'textareas' : 'inputs']
      assert.deepEqual(editors, rows.flatMap(([y,h], i) =>
        Object.entries(outline.columns).map(([mode,x]) =>
          [mode+(i+1),x,y,outline.width,h,outline.radius+'px'])))
      const name = key+'-'+states.length+'.png'
      const hashes = await capture(page,root+'/'+name,{store:root+'/frames'})
      states.push({tag:'multi'+(reverse?'reverse':'plain')+gap,...data,hashes})
    }
  }
  fs.writeFileSync(root+'/'+key+'.json', JSON.stringify({version,browser:browser.version(),clicks,states}))
  await page.close()
}

async function main() {
  assert.equal(version,'9.75.0')
  const root = fs.mkdtempSync('../../target/rust/caret-order-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const multiline of [false,true]) for (const scale of [1,2]) for (const dark of [false,true]) {
      await sample(browser,root,multiline,scale,dark)
    }
  } finally { await browser.close() }
}
main().catch(e=>{console.error(e);process.exitCode=1})
