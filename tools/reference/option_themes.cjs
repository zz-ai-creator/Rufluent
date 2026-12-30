const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['option_themes.jsx'], bundle:true, write:false}).outputFiles[0].text

function read(page) {
  return page.evaluate(() => {
    const rect = el => {
      const {x,y,width,height} = el.getBoundingClientRect()
      return [x,y,width,height]
    }
    const lists = [...document.querySelectorAll('.fui-Listbox')].map(list => {
      const active = document.getElementById(list.getAttribute('aria-activedescendant'))
      const rows = [...list.querySelectorAll('.fui-Option')].map(row => {
        const mark = row.querySelector('.fui-Option__checkIcon')
        const css = getComputedStyle(row), tick = getComputedStyle(mark)
        return {box:rect(row), label:row.textContent, mark:rect(mark), color:css.color,
          background:css.backgroundColor, fill:tick.backgroundColor, stroke:tick.borderTopColor,
          icon:tick.color, disabled:row.getAttribute('aria-disabled')==='true',
          selected:(row.getAttribute('aria-checked') ?? row.getAttribute('aria-selected'))==='true'}
      })
      return {name:list.getAttribute('aria-label'), role:list.role || list.getAttribute('role'),
        focused:list === document.activeElement, active:active?.textContent || null,
        box:rect(list), group:rect(list.querySelector('.fui-OptionGroup')),
        title:rect(list.querySelector('.fui-OptionGroup__label')),
        fill:getComputedStyle(list).backgroundColor, rows}
    })
    return {lists,button:rect(document.querySelector('.fui-Button'))}
  })
}

async function run() {
  const root = fs.mkdtempSync('../../target/rust/option-themes-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true, args:['--run-all-compositor-stages-before-draw']})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale, states = []
      const page = await browser.newPage({locale:'en-US', viewport:{width:652,height:240},
        deviceScaleFactor:scale, reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Option')
      let actions = []
      async function record(name) {
        await settle(page)
        const dom = await read(page)
        const hashes = await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        assert.deepEqual(await read(page),dom)
        states.push({name,actions,hashes,...dom})
        actions = []
      }
      async function keypress(k) { await page.keyboard.press(k); actions.push({key:k}) }
      async function move(p) { await page.mouse.move(...p); actions.push({pointerMove:p}) }
      async function down(p) { await page.mouse.down(); actions.push({pointerDown:p}) }
      async function up(p) { await page.mouse.up(); actions.push({pointerUp:p}) }
      const center = ([x,y,w,h]) => [x+w/2,y+h/2]
      const away = [4,4]
      await record('rest')
      await keypress('Tab')
      for (const name of ['single','multiple','nested']) {
        await keypress('Tab')
        await record(name)
      }
      const rows = states[0].lists.flatMap(l => l.rows)
      for (const index of [0,3,4,5,8]) {
        const p = center(rows[index].box)
        await move(p)
        await record('hover'+index)
        if (!rows[index].disabled) {
          await down(p)
          await record('press'+index)
          await move(away)
          await up(away)
        }
      }
      const change = center(states[0].button)
      for (const name of ['standard','restore']) {
        await move(change)
        await down(change)
        await up(change)
        await move(away)
        await record(name)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),theme,scale,states},null,1))
      console.log(key,states.length)
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e => {console.error(e);process.exitCode = 1})
