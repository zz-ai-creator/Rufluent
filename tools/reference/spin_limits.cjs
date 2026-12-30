// Run under tools/reference. One fresh page per held button and release sequence.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const version = require('@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const output = path.resolve(process.argv[2] || '../../target/rust')
const relative = path.relative(path.resolve('../../target/rust'),output)
assert(!relative.startsWith('..') && !path.isAbsolute(relative))
const root = fs.mkdtempSync(path.join(output,'spin-limits-web-'))
console.log(root)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
const {chromium} = require('playwright-core')
const code = require('esbuild').buildSync({
  stdin:{contents:fs.readFileSync(path.join(__dirname,'spin_limits.jsx'),'utf8'),
    resolveDir:process.cwd(),loader:'jsx'},
  bundle:true,write:false
}).outputFiles[0].text

async function record(context, theme, name, hit, sequence) {
  const page = await context.newPage()
  try {
    await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
    await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
    await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
    await page.evaluate(dark=>window.dark=dark,theme==='dark')
    await page.addScriptTag({content:code})
    const label = name + (name==='Upper' ? ' up' : ' down')
    const stepper = page.locator('button[aria-label="'+label+'"]')
    await stepper.waitFor({state:'attached'})
    await page.evaluate(()=>document.fonts.ready)
    const box = await stepper.boundingBox()
    const point = [box.x+(hit==='center'?box.width/2:2),box.y+box.height/2]
    await page.mouse.move(...point)
    await page.evaluate(({label,point})=>{
      const button = document.querySelector('button[aria-label="'+label+'"]')
      if (document.elementFromPoint(...point)?.closest('button')!==button) throw Error('missed button')
      window.events = []
      window.start = Date.now()
      for (const type of ['pointerdown','mousedown','pointerup','mouseup','mouseleave']) {
        document.addEventListener(type,e=>{
          const b = e.target.closest?.('button')
          if (type==='mouseleave' && b!==e.target) return
          window.events.push({type,x:e.clientX,y:e.clientY,
            button:b?.getAttribute('aria-label').replace(' ','-')??'outside',
            disabled:b?.disabled??false,hit:b?(b===e.target?'button':'child'):'outside',
            tag:e.target.tagName,ms:Date.now()-window.start})
        },true)
      }
    },{label,point})
    const rows = []
    async function snapshot(stage) {
      rows.push(await stepper.evaluate((el,stage)=>({
        stage, ms:Date.now()-window.start, disabled:el.disabled,
        value:el.parentElement.querySelector('input').value,
        events:window.events.slice(), requests:window.requests.map(([who,n,time])=>[who,n,time-window.start])
      }),stage))
    }
    await page.mouse.down()
    await snapshot('down')
    const leaveFirst = sequence.startsWith('leave')
    const duration = Number(sequence.split('-')[1])
    await page.clock.runFor(duration)
    await snapshot('held')
    if (leaveFirst) await page.mouse.move(6,6)
    else await page.mouse.up()
    await snapshot(leaveFirst?'left':'released')
    await page.clock.runFor(leaveFirst?500:1200-duration)
    await snapshot('waited')
    if (leaveFirst) await page.mouse.up()
    else await page.mouse.move(6,6)
    await snapshot(leaveFirst?'released':'left')
    await page.clock.runFor(500)
    await snapshot('settled')
    assert.deepEqual(rows[4].requests,rows[5].requests)
    assert.equal(rows[1].disabled,duration>=300)
    assert.equal(rows[1].requests.length,({150:1,600:3,1200:9})[duration])
    const events = rows[5].events
    for (const kind of ['pointerdown','mousedown','pointerup','mouseleave']) {
      assert.equal(events.filter(e=>e.type===kind).length,1)
    }
    const up = events.find(e=>e.type==='pointerup')
    assert.deepEqual([up.x,up.y],leaveFirst?[6,6]:point)
    if (leaveFirst || duration===150) assert.deepEqual(rows[1].requests,rows[5].requests)
    return {name,hit,sequence,box,point,rows}
  } finally {
    await page.close()
  }
}

async function run() {
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const context = await browser.newContext({
        viewport:{width:320,height:260},offline:true,deviceScaleFactor:scale,
      })
      const cases = []
      for (const name of ['Upper','Lower']) for (const hit of ['center','edge']) {
        for (const sequence of ['release-150','release-600','leave-600','leave-1200']) {
          const entry = await record(context,theme,name,hit,sequence)
          cases.push(entry)
          if (sequence==='release-600') {
            const last = entry.rows.at(-1)
            console.log(theme,scale,name,hit,last.requests.length,
              last.events.map(e=>e.type+'/'+e.tag).join(' '))
          }
        }
      }
      fs.writeFileSync(path.join(root,theme+'-'+scale+'.json'),
        JSON.stringify({version,browser:browser.version(),theme,scale,cases},null,2))
      await context.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(e=>{console.error(e);process.exitCode=1})
