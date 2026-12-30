// Run from tools/reference. Optional output parent must be under target/rust.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const local = require('node:module').createRequire(path.resolve('spin_commit.jsx'))
const base = path.resolve('../../target/rust')
const output = path.resolve(process.argv[2] || base)
const relative = path.relative(base,output)
assert(!relative.startsWith('..') && !path.isAbsolute(relative))
const root = fs.mkdtempSync(path.join(output,'spin-commit-web-'))
console.log(root)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
const version = local('@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const {chromium} = local('playwright-core')
const code = local('esbuild').buildSync({
  stdin:{contents:fs.readFileSync(path.join(__dirname,'spin_commit.jsx'),'utf8'),
    resolveDir:process.cwd(),loader:'jsx'},
  bundle:true,write:false
}).outputFiles[0].text

const names = ['Local','Accepted','Rejected','Fixed']
const sequences = [
  ['enter', ' 003.50 ', 'Enter','Enter','Tab'],
  ['blur', '04.25', 'Tab'],
  ['escape', '05.50', 'Escape','Tab'],
  ['invalid', 'a:]', 'Enter','Tab'],
  ['empty', '', 'Enter','Tab'],
  ['same', '2', 'Enter','Tab'],
  ['padded', '02.00', 'Enter','Tab'],
  ['prefix', ' 006.25 kg ', 'Enter','Tab'],
  ['step', null, 'ArrowUp','Enter','Tab'],
  ['same-display', '2 kg', 'Enter','Tab'],
]

async function observe(page,action) {
  if ('focus' in action) {
    await page.locator('input[aria-label="'+action.focus+'"]').focus()
  } else if ('replace' in action) {
    await page.keyboard.press('Control+a')
    if (action.replace === '') await page.keyboard.press('Backspace')
    else await page.keyboard.insertText(action.replace)
  } else {
    await page.keyboard.press(action.key)
  }
  return page.evaluate(async action => {
    await new Promise(requestAnimationFrame)
    const active = document.activeElement
    const inputs = [...document.querySelectorAll('input')].map(el => {
      const raw = el.getAttribute('aria-valuenow')
      if (raw !== el.ariaValueNow) throw Error('Attribute and IDL mismatch')
      return {name:el.getAttribute('aria-label'),value:el.value,raw,
        selection:el===active ? [el.selectionStart,el.selectionEnd] : null}
    })
    return {action,active:active.getAttribute('aria-label') || active.id,
      bound:Number(document.getElementById('bound').textContent),inputs,requests:window.requests.splice(0)}
  },action)
}

async function collect(page,theme) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark => window.dark=dark,theme==='dark')
  await page.addScriptTag({content:code})
  const cases = []
  for (const name of names) for (const [sequence,text,...keys] of sequences) {
    if (sequence==='same-display' && name!=='Fixed') continue
    const reset = await page.evaluate(async key => {
      window.resetExample(key)
      await document.fonts.ready
      return window.requests.splice(0)
    },cases.length)
    assert.deepEqual(reset,[])
    const actions = [{focus:name}]
    if (text !== null) actions.push({replace:text})
    actions.push(...keys.map(key=>({key})))
    const rows = []
    for (const action of actions) {
      const row = await observe(page,action)
      assert.deepEqual(row.inputs.map(field=>field.name),names)
      assert.equal(row.active,action.key==='Tab' ? names[names.indexOf(name)+1] || 'Done' : name)
      for (const field of row.inputs) {
        if (field.name===row.active) {
          const [start,end] = field.selection
          assert(0<=start && start<=end && end<=field.value.length)
        } else assert.equal(field.selection,null)
      }
      if ('focus' in action) {
        assert.equal(row.bound,2)
        assert.deepEqual(row.inputs.map(field=>field.value),['2','2','2','2 kg'])
      }
      if ('replace' in action) assert.equal(row.inputs.find(field=>field.name===name).value,text)
      assert(row.requests.every(request=>request.name===name))
      rows.push(row)
    }
    cases.push({name,sequence,rows})
  }
  assert.equal(cases.length,37)
  return cases
}

async function run() {
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    let first
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true,viewport:{width:520,height:420},deviceScaleFactor:scale})
      const cases = await collect(page,theme)
      fs.writeFileSync(path.join(root,theme+'-'+scale+'.json'),
        JSON.stringify({version,browser:browser.version(),theme,scale,cases},null,2))
      if (first) assert.deepEqual(cases,first)
      first ??= cases
      console.log(browser.version(),theme,scale,cases.length,cases.flatMap(test=>test.rows).length)
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(error=>{console.error(error);process.exitCode=1})
