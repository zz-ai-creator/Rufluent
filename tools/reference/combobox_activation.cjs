// From tools/reference:
//   node combobox_activation.cjs
//   node combobox_activation.cjs --retry <previous-output>
//   node combobox_activation.cjs --verify <complete-output>
'use strict'

const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {createHash} = require('node:crypto')

const profiles = ['light-1', 'light-2', 'dark-1', 'dark-2']
const viewport = {width:480, height:520}
const arrow = [253,88], editor = [80,88], outside = [403,394]
const kd = keyDown => ({keyDown}), ku = keyUp => ({keyUp}), click = click => ({click})
const cases = {
  pointer:[
    'start',arrow,'down','up','down','up','down',outside,'up',arrow,'down',outside,arrow,'up',
    editor,'down','up','down',outside,'up',editor,'down','up',outside,
  ],
  keys:[
    'start','Tab','Tab','Tab',kd('Enter'),ku('Enter'),'Tab',kd('Space'),ku('Space'),'Tab',
    kd('Space'),ku('Space'),'Tab',kd('Escape'),ku('Escape'),'Tab','Tab','Shift+Tab',
    kd('Enter'),ku('Enter'),'Tab',kd('Enter'),ku('Enter'),
  ],
  click:[
    'start',click('Open Colors'),click('Open Colors'),click('Colors'),click('Colors'),'Tab',
    click('Open Colors'),click('Open Colors'),'Tab',click('Colors'),click('Colors'),
  ],
}
const digest = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const load = file => JSON.parse(fs.readFileSync(file,'utf8'))
const save = (file, data) => fs.writeFileSync(file,JSON.stringify(data,null,2)+'\n')

async function observe(page) {
  await page.evaluate(() => {
    window.trace = []
    window.identify = n => {
      if (!n || n === document.body || n === document.documentElement) return null
      if (n === document.querySelector('.fui-Combobox__input')) return 'Colors'
      if (n === document.querySelector('.fui-Combobox__expandIcon')) return 'Open Colors'
      const host = n.closest?.('.fui-Combobox__expandIcon,[role=option],button')
      return host?.getAttribute('aria-label') || host?.textContent || n.classList?.[0] || n.nodeName
    }
    const types = [
      'pointerdown','pointerup','pointercancel','mousedown','mouseup','click','dblclick',
      'keydown','keyup','focusin','focusout','change','input','beforeinput',
    ]
    for (const phase of ['capture','bubble']) for (const type of types) {
      document.addEventListener(type, event => {
        window.trace.push({
          phase, type, target:window.identify(event.target), targetTag:event.target.nodeName,
          related:window.identify(event.relatedTarget), key:event.key ?? null,
          pointerType:event.pointerType ?? null, button:event.button ?? null, buttons:event.buttons ?? null,
          detail:event.detail ?? null, prevented:event.defaultPrevented,
          cancelable:event.cancelable, trusted:event.isTrusted,
          focused:window.identify(document.activeElement),
          expanded:document.querySelector('.fui-Combobox__input').getAttribute('aria-expanded'),
          history:document.querySelector('#log').textContent,
        })
      }, phase === 'capture')
    }
  })
}

async function act(page, action) {
  if (action === 'start') return
  if (Array.isArray(action)) return page.mouse.move(...action)
  if (action === 'down' || action === 'up') return page.mouse[action]()
  if (typeof action === 'string') return page.keyboard.press(action)
  if (action.keyDown) return page.keyboard.down(action.keyDown)
  if (action.keyUp) return page.keyboard.up(action.keyUp)
  if (action.click) {
    // HTMLElement.click() has detail zero and generates no pointer edges.
    return page.evaluate(name => {
      const selector = name === 'Colors' ? '.fui-Combobox__input' : '.fui-Combobox__expandIcon'
      document.querySelector(selector).click()
    },action.click)
  }
  throw Error(JSON.stringify(action))
}

async function read(page, cdp) {
  const dom = await page.evaluate(() => {
    const node = document.querySelector('input')
    const arrow = document.querySelector('.fui-Combobox__expandIcon')
    const root = document.querySelector('.fui-Combobox')
    const all = [...document.querySelectorAll('[role=option]')]
    const activeId = node.getAttribute('aria-activedescendant')
    const current = document.getElementById(activeId)?.textContent ?? null
    const selector = '.fui-Combobox,.fui-Combobox__input,.fui-Combobox__expandIcon,.fui-Listbox,.fui-Option'
    const boxes = [...document.querySelectorAll(selector)].map(n => {
      const {x,y,width,height} = n.getBoundingClientRect()
      const style = getComputedStyle(n)
      return {
        x,y,width,height,cls:n.classList[0],name:n.getAttribute('aria-label'),text:n.textContent,
        display:style.display,visibility:style.visibility,
      }
    }).filter(box => box.width && box.height)
    const attributes = n => Object.fromEntries([...n.attributes]
      .filter(k => k.name.startsWith('aria-') || ['role','tabindex','type','id'].includes(k.name))
      .map(k => [k.name,k.value]))
    return {
      active:window.identify(document.activeElement),focusVisible:document.activeElement.matches(':focus-visible'),
      value:node.value,selection:[node.selectionStart,node.selectionEnd],expanded:node.getAttribute('aria-expanded') === 'true',
      current,activeId,history:document.querySelector('#log').textContent,
      trigger:attributes(node),arrow:attributes(arrow),root:attributes(root),
      options:all.map(n => [n.textContent,n.getAttribute('aria-selected') === 'true']),
      rawOptions:all.map(n => ({text:n.textContent,...attributes(n)})),
      visible:all.filter(n => n.checkVisibility({visibilityProperty:true,opacityProperty:true}) &&
        n.getBoundingClientRect().height).map(n => n.textContent),
      boxes,events:window.trace.splice(0),
    }
  })
  const {nodes} = await cdp.send('Accessibility.getFullAXTree')
  dom.ax = nodes.filter(n => !n.ignored && ['combobox','listbox','option','button'].includes(n.role.value))
    .map(n => ({
      role:n.role.value,name:n.name?.value ?? null,value:n.value?.value ?? null,
      attrs:Object.fromEntries((n.properties ?? []).map(p => [
        p.name,p.value.value ?? p.value.relatedNodes?.map(r => r.idref ?? null) ?? null,
      ])),
    }))
  dom.exposed = dom.ax.filter(n => n.role === 'option').map(n => [n.name,n.attrs.selected])
  return dom
}

function check(row) {
  assert.equal(row.arrow['aria-expanded'],row.trigger['aria-expanded'])
  assert.equal(row.trigger['aria-expanded'],String(row.expanded))
  assert.deepEqual(row.exposed,row.expanded ? row.options : [])
  assert.deepEqual(row.visible,row.exposed.map(n => n[0]))
  assert(row.rawOptions.every(n => ['true','false'].includes(n['aria-selected'])))
  if (row.action.click) {
    assert(!row.events.some(e => ['pointerdown','pointerup','mousedown','mouseup'].includes(e.type)))
    const clicks = row.events.filter(e => e.phase === 'capture' && e.type === 'click')
    assert.equal(clicks.length,1)
    assert.equal(clicks[0].target,row.action.click)
    assert.equal(clicks[0].detail,0)
    assert.equal(clicks[0].trusted,false)
  }
}

// Accept complete profiles only. Check the attempt log as well as both copies of each PNG.
function verifyProfile(dir, key) {
  const doc = load(path.join(dir,key+'.json'))
  assert.equal(doc.version,'9.75.0')
  assert.match(doc.browser,/^159\./)
  assert.equal(doc.theme+'-'+doc.scale,key)
  assert.deepEqual(doc.cases,cases)
  assert.deepEqual(Object.keys(doc.states),Object.keys(cases))
  const attempts = fs.readFileSync(path.join(dir,'frames','attempts.jsonl'),'utf8')
    .trim().split(/\r?\n/).map(s => JSON.parse(s)).filter(a => a.sample.startsWith(key+'-'))
  const records = new Map(attempts.map(a => [a.sample,a]))
  assert.equal(attempts.length,58)
  assert.equal(records.size,58)
  const trace = {}
  for (const [name,steps] of Object.entries(cases)) {
    const rows = doc.states[name]
    assert.deepEqual(rows.map(r => r.action),steps)
    trace[name] = rows.map(row => {
      const {image,hashes,...state} = row
      check(row)
      return state
    })
    for (const [index,row] of rows.entries()) {
      assert.equal(row.image,[key,name,index].join('-')+'.png')
      const sha = digest(path.join(dir,row.image))
      assert.deepEqual(row.hashes,Array(5).fill(sha))
      assert.deepEqual(records.get(row.image).hashes,row.hashes)
      assert.equal(records.get(row.image).scale,doc.scale)
      assert.equal(digest(path.join(dir,'frames',sha+'.png')),sha)
    }
  }
  return {doc,attempts,trace}
}

function verify(dir) {
  let first
  for (const key of profiles) {
    const {doc,trace} = verifyProfile(dir,key)
    if (!first) first = {browser:doc.browser,trace}
    else assert.deepEqual({browser:doc.browser,trace},first)
  }
  console.log('Verified 4 profiles, 232 states, 5 samples each')
}

function keepProfile(from, out, key) {
  const {doc,attempts} = verifyProfile(from,key)
  for (const row of Object.values(doc.states).flat()) {
    const frame = 'frames/'+row.hashes[0]+'.png'
    fs.copyFileSync(path.join(from,row.image),path.join(out,row.image))
    if (!fs.existsSync(path.join(out,frame))) fs.copyFileSync(path.join(from,frame),path.join(out,frame))
  }
  fs.appendFileSync(path.join(out,'frames','attempts.jsonl'),attempts.map(a=>JSON.stringify(a)+'\n').join(''))
  fs.copyFileSync(path.join(from,key+'.json'),path.join(out,key+'.json'))
}

async function sample(browser, code, out, key) {
  const {capture,settle} = require('./stable.cjs')
  const [theme,dpr] = key.split('-')
  const scale = Number(dpr), states = {}, failures = []
  for (const [name,steps] of Object.entries(cases)) {
    const page = await browser.newPage({
      offline:true,locale:'en-US',viewport,deviceScaleFactor:scale,reducedMotion:'reduce',
    })
    try {
      const errors = []
      page.on('pageerror', e => errors.push(e.message))
      page.on('request', r => { if (/^https?:/.test(r.url())) errors.push('External request '+r.url()) })
      const cdp = await page.context().newCDPSession(page)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark,theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Combobox')
      await page.addStyleTag({content:'input { caret-animation: manual }'})
      assert.equal(await page.locator('input').evaluate(n => getComputedStyle(n).caretAnimation),'manual')
      await settle(page)
      await page.waitForTimeout(500)
      await settle(page)
      await observe(page)
      const rows = states[name] = []
      for (const [i,action] of steps.entries()) {
        await act(page,action)
        await settle(page)
        const image = [key,name,i].join('-')+'.png'
        let hashes = null
        try {
          hashes = await capture(page,out+'/'+image,{store:out+'/frames',caret:'initial'})
        } catch (error) {
          const prefix = 'Unstable Web capture: '
          if (!error.message.startsWith(prefix)) throw error
          failures.push(JSON.parse(error.message.slice(prefix.length)))
          console.error('Rejected',image)
        }
        const row = {action,image,hashes,...await read(page,cdp)}
        check(row)
        rows.push(row)
      }
      assert.deepEqual(errors,[])
    } finally {
      await page.close()
    }
  }
  const report = {version:'9.75.0',browser:browser.version(),theme,scale,cases,states}
  if (failures.length) {
    save(path.join(out,key+'.rejected.json'),{...report,failures})
    return false
  }
  save(path.join(out,key+'.json'),report)
  verifyProfile(out,key)
  return true
}

async function run(args) {
  if (args[0] === '--verify' && args.length === 2) return verify(path.resolve(args[1]))
  assert(!args.length || (args[0] === '--retry' && args.length === 2),
    'Usage: node combobox_activation.cjs [--verify DIR | --retry DIR]')
  const previous = args.length ? path.resolve(args[1]) : null
  const fixture = path.join(__dirname,'comboboxes.jsx')
  const version = require('@fluentui/react-components/package.json').version
  assert.equal(version,'9.75.0')
  const parent = path.resolve(__dirname,'../../target/rust')
  fs.mkdirSync(parent,{recursive:true})
  const out = fs.mkdtempSync(path.join(parent,'combo-activation-web-'))
  console.log(out)
  fs.mkdirSync(path.join(out,'frames'))
  process.env.TEMP = process.env.TMP = process.env.TMPDIR = out
  const {chromium} = require('playwright-core')
  const code = require('esbuild').buildSync({entryPoints:[fixture],bundle:true,write:false}).outputFiles[0].text
  const browser = await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
  try {
    assert.match(browser.version(),/^159\./)
    const environment = {
      version,browser:browser.version(),node:process.version,react:require('react/package.json').version,
      scriptHash:digest(__filename),fixtureHash:digest(fixture),stableHash:digest(path.join(__dirname,'stable.cjs')),
      offline:true,viewport,locale:'en-US',reducedMotion:'reduce',
    }
    save(path.join(out,'environment.json'),environment)
    save(path.join(out,'steps.json'),cases)
    if (previous) {
      assert.deepEqual(load(path.join(previous,'environment.json')),environment)
      assert(profiles.some(key => fs.existsSync(path.join(previous,key+'.rejected.json'))))
      save(path.join(out,'retry.json'),{from:previous})
    }
    const rejected = []
    for (const key of profiles) {
      if (previous && !fs.existsSync(path.join(previous,key+'.rejected.json'))) {
        keepProfile(previous,out,key)
        console.log('Verified and retained',key)
      } else if (!await sample(browser,code,out,key)) {
        rejected.push(key)
      } else {
        console.log('Captured',key)
      }
    }
    if (rejected.length) throw Error('Unstable profiles: '+rejected.join(', ')+'. Retry complete profiles with --retry '+out)
    verify(out)
  } finally {
    await browser.close()
  }
}
run(process.argv.slice(2)).catch(error=>{console.error(error.stack);process.exitCode=1})
