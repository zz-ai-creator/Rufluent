const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const root = '../../target/tooltip'
const code = require('esbuild').buildSync({entryPoints:['tooltip.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text

async function setup(browser, scheme, scale, timed) {
  const page = await browser.newPage({viewport:{width:512,height:240},deviceScaleFactor:scale,reducedMotion:'reduce'})
  if (timed) {
    const time = new Date('2026-01-01T00:00:00Z')
    await page.clock.install({time})
    await page.clock.pauseAt(new Date(time.getTime()+2000))
  }
  await page.setContent('<body style="margin:0"><main></main></body>')
  await page.evaluate(s=>window.scheme=s,scheme)
  await page.addScriptTag({content:code})
  await page.waitForSelector('button',{state:'attached'})
  return page
}

async function snapshot(page) {
  return page.evaluate(()=>{
    const box = el => {
      const {x,y,width,height}=el.getBoundingClientRect()
      return {x,y,width,height}
    }
    const elements = Array.from(document.querySelectorAll('[role=tooltip]'))
    return {
      events:window.events,
      focus:document.activeElement === document.body ? null : document.activeElement.innerText,
      tips:elements.filter(el=>el.offsetWidth && getComputedStyle(el).visibility!=='hidden')
        .map(el=>({text:el.innerText,...box(el)})),
      buttons:Array.from(document.querySelectorAll('button'),el=>({
        text:el.innerText, name:el.getAttribute('aria-label') || el.innerText,
        description:document.getElementById(el.getAttribute('aria-describedby'))?.textContent ?? null,
        ...box(el)
      }))
    }
  })
}

async function timing(browser) {
  const page = await setup(browser,'light',1,true)
  const trace = []
  const buttons = (await snapshot(page)).buttons
  async function step(action) {
    if (typeof action==='number') await page.clock.runFor(action)
    else if (action==='away') await page.mouse.move(4,4)
    else if (action==='tip') {
      const tip=(await snapshot(page)).tips[0]
      await page.mouse.move(tip.x+tip.width/2,tip.y+tip.height/2)
    } else if (action.startsWith('hover ')) {
      const b = buttons.find(b=>b.text===action.slice(6))
      await page.mouse.move(b.x+b.width/2,b.y+b.height/2)
    } else await page.keyboard.press(action)
    trace.push({action,...await snapshot(page)})
  }
  for (const action of ['hover Save',249,1,32,'tip',300,'away',249,1,32,
    'hover Info',99,1,32,'away',149,1,32,'hover Save',282,'hover Copy',32,
    'Escape',300,'away','Tab',249,1,32,'Tab',32,'Escape',300]) await step(action)
  await page.close()
  return trace
}

function verifyTiming(trace) {
  const expected = [
    ['Save',true], ['Save',false], ['Info',true], ['Info',false],
    ['Save',true], ['Copy',true], ['Save',false], ['Copy',false],
    ['Save',true], ['Save',false], ['Copy',true], ['Copy',false]
  ]
  const checkpoints = [
    [1,0,null], [2,1,'Save changes'], [5,1,'Save changes'], [7,1,'Save changes'],
    [8,2,null], [11,2,null], [12,3,'More information'], [15,3,'More information'],
    [16,4,null], [19,5,'Save changes'], [21,7,'Copy link'], [23,8,null],
    [26,8,null,'Save'], [27,9,'Save changes','Save'], [30,11,'Copy link','Copy'],
    [32,12,null,'Copy']
  ]
  for(const [index,count,tip,focus=null] of checkpoints) {
    const entry=trace[index]
    assert.deepEqual(entry.events,expected.slice(0,count),'events at '+index)
    assert.deepEqual(entry.tips.map(t=>t.text),tip?[tip]:[],'visibility at '+index)
    assert.equal(entry.focus,focus,'focus at '+index)
  }
}

async function run() {
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try {
    report.timing=await timing(browser)
    fs.writeFileSync(root+'/timing.json',JSON.stringify(report.timing,null,2))
    verifyTiming(report.timing)
    for(const scheme of ['light','dark']) for(const scale of [1,2]) {
      const key=scheme+'-'+scale
      const page=await setup(browser,scheme,scale,false)
      await settle(page)
      const trace=report.cases[key]=[await snapshot(page)]
      for (const label of ['Save','Copy','Info']) {
        const button=page.locator('button').filter({hasText:label})
        await button.hover()
        await page.locator('[role=tooltip]:visible').first().waitFor({timeout:3000})
        await settle(page)
        const state=await snapshot(page)
        assert.equal(state.tips.length,1)
        state.frames=await capture(page,root+'/'+key+'-'+label+'.png',{store:root+'/frames'})
        trace.push(state)
        await page.keyboard.press('Escape')
        await page.waitForSelector('[role=tooltip]:visible',{state:'hidden',timeout:3000})
        await page.mouse.move(4,4)
      }
      trace.push(await snapshot(page))
      assert.deepEqual(trace.map(s=>s.tips.map(t=>t.text)),
        [[],['Save changes'],['Copy link'],['More information'],[]])
      assert.deepEqual(trace.at(-1).events,['Save','Copy','Info'].flatMap(name=>[[name,true],[name,false]]))
      for(const state of trace) {
        assert.equal(state.focus,null)
        assert.deepEqual(state.buttons.map(b=>[b.name,b.description]),[
          ['Save','Save changes'],['Copy link',null],['Info',null],['After',null]
        ])
      }
      console.log(key,'verified')
      await page.close()
    }
    fs.writeFileSync(root+'/react.json',JSON.stringify(report,null,2))
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error);process.exitCode=1})
