const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const stableChildren = process.argv[2] === '--stable-children'
assert.equal(process.argv.length, stableChildren ? 3 : 2)
const code = require('esbuild').buildSync({
  entryPoints:['combobox_replacement.jsx'], bundle:true, write:false,
}).outputFiles[0].text

const cases = {}
const focus = {focus:'Colors'}, end = {focus:'Done'}, all = 'Control+a'
const last = {select:[3,4]}, down = 'ArrowDown', up = 'ArrowUp', enter = 'Enter'
for (const [name, edits] of Object.entries({
  back:['b',up], forward:['b','End'], miss:['x',down],
  selected:[down,down,enter,down,up],
})) {
  const replacement = name === 'selected' ? [last,'e'] : [all,edits[0]]
  cases['local-' + name] = [focus,...edits,...replacement,enter,end]
  cases['control-' + name] = [focus,...edits,enter,end]
}
for (const mode of ['Accept','Reject','Rewrite']) {
  for (const [name, edits] of Object.entries({
    same:[down,'Home',last,'e'],
    closed:[last,'e'],
    different:[down,'Home',all,'d'],
    twice:[down,all,'d','Home',all,'d'],
    other:[down,all,'d','Home',all,'b'],
    casing:[down,all,'B','Home',all,'b'],
    steady:[down,all,'d','Home',all,{insert:'Denim'}],
  })) cases[mode + '-' + name] = [{focus:mode},enter,focus,...edits,enter,end]
}
for (const [kind, steps] of Object.entries({
  keyboard:['b'], insert:[{insert:'b'}],
  composing:[{preedit:'b'},{commit:'b'}],
  changed:[{preedit:'x'},{commit:'b'}],
})) cases['space-' + kind] = [focus,'b',up,all,...steps,'Space',end]
cases['typing-ime'] = [focus,'b',all,{preedit:'b'},{commit:'b'},'Space',end]
cases['closed-insert'] = [focus,down,down,enter,last,{insert:'e'},down,enter,end]
cases['closed-ime'] = [focus,down,down,enter,last,{preedit:'e'},{commit:'e'},down,enter,end]
cases['cursor'] = [focus,'b','ArrowLeft','ArrowRight',enter,end]

async function act(page, cdp, step) {
  if (typeof step === 'string') await page.keyboard.press(step)
  else if (step.focus) {
    await page.evaluate(name => {
      const el = name === 'Colors' ? document.querySelector('[role=combobox]') :
        Array.from(document.querySelectorAll('button')).find(n => n.textContent === name)
      el.focus()
    }, step.focus)
  } else if (step.select) await page.evaluate(([a,b]) => document.activeElement.setSelectionRange(a,b), step.select)
  else if (step.preedit) await cdp.send('Input.imeSetComposition', {
    text:step.preedit, selectionStart:step.preedit.length, selectionEnd:step.preedit.length,
  })
  else if (step.commit || step.insert) await cdp.send('Input.insertText', {text:step.commit || step.insert})
  else throw Error('Unknown edit')
  await settle(page)
  const dom = await page.evaluate(() => {
    const node = document.querySelector('[role=combobox]')
    const focused = document.activeElement
    const selected = n => {
      const raw = n.getAttribute('aria-selected')
      if (!['true','false'].includes(raw)) throw Error('Expected an explicit aria-selected')
      return [n.textContent,raw === 'true']
    }
    const rect = n => {
      const {x,y,width,height} = n.getBoundingClientRect()
      return {x,y,width,height}
    }
    const options = [...document.querySelectorAll('[role=option]')]
    return {
      value:node.value, focused:focused === node ? 'Colors' : focused.textContent,
      expanded:node.getAttribute('aria-expanded') === 'true',
      selection:[node.selectionStart,node.selectionEnd],
      current:document.getElementById(node.getAttribute('aria-activedescendant'))?.textContent ?? null,
      options:options.map(selected),
      boxes:[...document.querySelectorAll('.fui-Combobox,.fui-Combobox__input,.fui-Listbox,.fui-Option')]
        .map(rect).filter(box => box.height && box.width),
      labels:['mode','model','history','events'].map(id => document.getElementById(id).textContent),
      documentEvents:window.nativeEvents,
    }
  })
  const {nodes} = await cdp.send('Accessibility.getFullAXTree')
  dom.exposed = nodes.filter(n => !n.ignored && n.role.value === 'option')
    .map(n => [n.name.value, n.properties.find(p => p.name === 'selected').value.value])
  assert.deepEqual(dom.exposed, dom.expanded ? dom.options : [])
  return dom
}

async function run() {
  const root = fs.mkdtempSync('../../target/rust/combo-replacement-web-')
  console.log(path.resolve(root))
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const id = theme + '-' + scale
      const page = await browser.newPage({locale:'en-US',offline:true,deviceScaleFactor:scale,
        viewport:{width:620,height:520},reducedMotion:'reduce'})
      const errors = []
      page.on('pageerror', e => errors.push(e.message))
      const cdp = await page.context().newCDPSession(page)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(cfg => { Object.assign(window, cfg) }, {dark:theme === 'dark',stableChildren})
      await page.addScriptTag({content:code})
      await page.addStyleTag({content:'input { caret-animation:manual }'})
      const states = {}
      for (const [name,steps] of Object.entries(cases)) {
        await page.evaluate(name => window.reset(name), name)
        const rows = states[name] = []
        for (const [index,step] of steps.entries()) {
          const row = await act(page,cdp,step)
          if (['local-back','Accept-twice','Reject-twice','Rewrite-steady'].includes(name) &&
              [steps.length - 3,steps.length - 2].includes(index)) {
            row.image = [id,name,index].join('-') + '.png'
            row.hashes = await capture(page,root+'/'+row.image,{store:root+'/frames',caret:'initial'})
          }
          rows.push(row)
        }
      }
      assert.deepEqual(errors,[])
      const report = {version,browser:browser.version(),stableChildren,theme,scale,cases,states}
      fs.writeFileSync(root+'/'+id+'.json',JSON.stringify(report,null,2))
      console.log(id, Object.keys(cases).length, Object.values(cases).flat().length)
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e => {console.error(e);process.exitCode=1})
