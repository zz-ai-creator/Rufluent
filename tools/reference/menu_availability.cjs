const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const activation = process.argv[2] === '--activation'
assert.equal(process.argv.length, activation ? 3 : 2)
const code = require('esbuild').buildSync({entryPoints:['menu_availability.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run() {
  const root = fs.mkdtempSync('../../target/rust/menu-'+(activation?'activation':'availability')+'-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale, states = {}, errors = []
      const page = await browser.newPage({offline:true,viewport:{width:460,height:activation?404:320},deviceScaleFactor:scale,reducedMotion:'reduce'})
      page.on('pageerror', e=>errors.push(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.evaluate(value=>window.activation=value,activation)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      async function record(name, actions, events) {
        const frames = await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows = await page.locator('button').evaluateAll(nodes=>nodes.map(el=>{
          const style = getComputedStyle(el)
          const text = [...el.childNodes].find(node=>node.nodeType===Node.TEXT_NODE && node.textContent===el.textContent)
          const range = document.createRange()
          range.selectNodeContents(text)
          return {title:el.textContent, label:el.getAttribute('aria-label'), text:range.getBoundingClientRect().toJSON(),
            ...(window.activation ? {fragments:[...range.getClientRects()].map(r=>r.toJSON()),
              hover:el.matches(':hover'), active:el.matches(':active'), padding:style.paddingLeft,
              stroke:style.borderTopWidth} : {}),
            box:el.getBoundingClientRect().toJSON(), focus:el===document.activeElement,
            disabled:el.disabled, unavailable:el.getAttribute('aria-disabled'), expanded:el.getAttribute('aria-expanded'),
            dir:style.direction, font:[style.fontSize,style.fontWeight,style.lineHeight],
            background:style.backgroundColor, border:style.borderColor, color:style.color,
            icons:[...el.querySelectorAll('svg')].map(svg=>svg.getBoundingClientRect().toJSON())}
        }))
        assert.equal(rows.length,activation?10:12)
        if (name==='rest') for (const {label} of rows)
          assert.equal(await page.getByRole('button',{name:label,exact:true}).count(),1)
        assert.deepEqual(await page.evaluate(()=>window.events),events)
        assert.deepEqual(errors,[])
        states[name] = {actions,events,frames,rows}
      }
      await record('rest',[],[])
      if (activation) await activate(page,states,record)
      else await unavailable(page,states,record)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      console.log(key,Object.keys(states).length)
      await page.close()
    }
  } finally {await browser.close()}
}

async function activate(page,states,record) {
  const events = []
  for (let i=0;i<10;i++) {
    const key = i%2 ? 'Space' : 'Enter'
    await page.mouse.move(8,8)
    await page.keyboard.press('Tab')
    await page.keyboard.press(key)
    events.push(i)
    await record('open'+i,[{pointerMove:[8,8]},{key:'Tab'},{key}],[...events])
    const row = states['open'+i].rows[i]
    assert.equal(row.focus,true)
    assert.equal(row.expanded,'true')
    const {x,y,width,height} = row.icons[i%2]
    const point = [Math.round(x+width/2),Math.round(y+height/2)]
    await page.mouse.move(...point)
    await record('hover'+i,[{pointerMove:point}],[...events])
    await page.mouse.down()
    await record('press'+i,[{pointerDown:point}],[...events])
    await page.mouse.up()
    events.push(i)
    await record('close'+i,[{pointerUp:point}],[...events])
    assert.equal(states['close'+i].rows[i].expanded,'false')
  }
  await page.mouse.move(8,8)
  await record('leave',[{pointerMove:[8,8]}],events)
}

async function unavailable(page,states,record) {
      for (let i=1;i<=11;i++) {
        const keys = i===11 ? ['Tab','Enter'] : ['Tab','Enter','Space']
        for (const k of keys) await page.keyboard.press(k)
        await record('focus'+i,keys.map(key=>({key})),i===11?[11]:[])
        assert.equal(states['focus'+i].rows[i].focus,true)
      }
      let release = []
      for (let i=0;i<12;i++) {
        const {x,y,width,height} = states.rest.rows[i].icons[i%2]
        const point = [Math.round(x+width/2),Math.round(y+height/2)]
        await page.mouse.move(...point)
        await record('hover'+i,[...release,{pointerMove:point}],[11])
        await page.mouse.down()
        await record('press'+i,[{pointerDown:point}],[11])
        await page.mouse.up()
        release = [{pointerUp:point}]
      }
      await record('released',release,[11,11])
}
run().catch(e=>{console.error(e);process.exitCode=1})
