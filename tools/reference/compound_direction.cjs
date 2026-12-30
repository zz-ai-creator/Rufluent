const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['compound_direction.jsx'], bundle:true, write:false,
}).outputFiles[0].text

async function record(page,root,key,phase) {
  const frames = await capture(page,root+'/'+key+'-'+phase+'.png',{store:root+'/frames'})
  const rows = await page.locator('button').evaluateAll(buttons => buttons.map(el => {
    function box(node) {
      const {x,y,width,height} = node.getBoundingClientRect()
      return {x,y,width,height}
    }
    function text(node) {
      const range = document.createRange()
      range.selectNodeContents(node)
      const s = getComputedStyle(node.parentElement)
      return {text:node.textContent,lines:range.getClientRects().length,
              fontSize:parseFloat(s.fontSize),fontWeight:+s.fontWeight,lineHeight:parseFloat(s.lineHeight)}
    }
    const content = el.querySelector('.fui-CompoundButton__contentContainer')
    const detail = el.querySelector('.fui-CompoundButton__secondaryContent')
    const icon = el.querySelector('svg')
    return {box:box(el), icon:icon && box(icon), focused:el===document.activeElement,
            align:getComputedStyle(content).textAlign, dir:getComputedStyle(content).direction,
            title:text(content.firstChild), detail:text(detail.firstChild)}
  }))
  const events = await page.evaluate(()=>window.events.slice())
  return {rows,events,frames}
}
async function run() {
  const root = fs.mkdtempSync('../../target/rust/compound-direction-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key=theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:448,height:464},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      const states = {rest:await record(page,root,key,'rest')}
      const rows = states.rest.rows
      assert.equal(rows.length,8)
      for(const [i,row] of rows.entries()){
        const name = row.title.text+' '+row.detail.text
        assert.equal(await page.getByRole('button',{name,exact:true}).count(),1,name)
        assert.equal(row.dir,i<4?'ltr':'rtl')
        assert.equal(row.align,i<4?'left':'right')
        assert(row.box.y+row.box.height<=428)
        if(i%4===2)assert(row.title.lines>1)
        if(i%4===3)assert(row.detail.lines>1)
      }
      for(let i=0;i<5;i++)await page.keyboard.press('Tab')
      states.focus=await record(page,root,key,'focus')
      assert(states.focus.rows[4].focused)
      await page.keyboard.press('Enter')
      const {x,y,width,height}=rows[5].icon
      await page.mouse.move(Math.round(x+width/2),Math.round(y+height/2))
      states.hover=await record(page,root,key,'hover')
      await page.mouse.down()
      states.press=await record(page,root,key,'press')
      await page.mouse.up()
      states.end=await record(page,root,key,'end')
      assert.deepEqual(states.end.events,[4,5])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      console.log(key,rows.map(r=>r.box.height).join(','))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
