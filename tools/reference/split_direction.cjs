const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const toolbar = process.argv[2] === '--toolbar'
const primaryOnly = toolbar || process.argv[2] === '--primary'
const messageActions = process.argv[2] === '--message-actions'
const wrapping = primaryOnly || messageActions || process.argv[2] === '--wrapping'
assert.ok(process.argv.length === 2 || (process.argv.length === 3 && wrapping))
const code = require('esbuild').buildSync({
  entryPoints: ['split_direction.jsx'], bundle: true, write: false,
}).outputFiles[0].text

// A changing frame invalidates all five samples. Retry without switching direction.
// capture keeps each unsuccessful set in the frame store.
async function stable(page, path) {
  for (let attempt=1; ; attempt++) {
    try {
      return await capture(page, path, {caret:'initial'})
    } catch (error) {
      if (attempt === 8 || !error.message.startsWith('Unstable Web capture:')) throw error
    }
  }
}

async function run() {
  const suite = toolbar ? 'toolbar-wrapping' : messageActions ? 'split-message-actions' :
    primaryOnly ? 'button-wrapping' : wrapping ? 'split-wrapping' : 'split-direction'
  const root = fs.mkdtempSync('../../target/rust/'+suite+'-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      for (let attempt=1; attempt<=3; attempt++) {
        const page = await browser.newPage({
          offline:true, viewport:{width:messageActions?796:760,height:toolbar?700:620}, deviceScaleFactor:scale, reducedMotion:'reduce',
        })
        try {
          await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
          await page.evaluate(settings=>{Object.assign(window,settings)}, {
            dark:theme==='dark',wrapping,primaryOnly,messageActions,toolbarLabels:toolbar,
          })
          await page.addScriptTag({content:code})
          await page.waitForSelector(primaryOnly ? '[data-column] button' : '.fui-SplitButton')
          const states = []
          for (const direction of ['ltr','rtl','ltr']) {
            if (states.length) await page.getByRole('button',{name:'Reverse',exact:true}).evaluate(b=>b.click())
            await page.waitForFunction(d=>document.querySelector('.fui-FluentProvider').dir===d,direction)
            const hashes = await stable(page, root+'/'+key+'-'+states.length+'.png')
            const groups = await page.locator('[data-column]').evaluateAll(cols=>{
              function box(el) {
                const {x,y,width,height} = el.getBoundingClientRect()
                return {x,y,width,height}
              }
              function button(b) {
                const s = getComputedStyle(b)
                let caption
                if (window.wrapping && b.textContent) {
                  const range = document.createRange()
                  const text = document.createTreeWalker(b,NodeFilter.SHOW_TEXT).nextNode()
                  range.selectNodeContents(text)
                  const fragments = Array.from(range.getClientRects(), ({x,y,width,height})=>({x,y,width,height}))
                  const icon = b.querySelector('svg')?.parentElement
                  const i = icon && getComputedStyle(icon)
                  caption = {box:box(range),fragments,lines:fragments.length,align:s.textAlign,
                    padding:[s.paddingLeft,s.paddingRight].map(parseFloat),
                    icon:icon && {box:box(icon),margin:[i.marginLeft,i.marginRight].map(parseFloat)}}
                  if (window.toolbarLabels) {
                    caption.axis = s.flexDirection
                    caption.after = !!icon && !!(text.compareDocumentPosition(icon) & Node.DOCUMENT_POSITION_FOLLOWING)
                  }
                }
                return {box:box(b),label:b.getAttribute('aria-label')||b.textContent,
                  caption,disabled:b.disabled,dir:s.direction,font:[s.fontSize,s.fontWeight,s.lineHeight],
                  borders:[s.borderLeftWidth,s.borderRightWidth,s.borderLeftColor,s.borderRightColor],
                  corners:[s.borderTopLeftRadius,s.borderTopRightRadius,s.borderBottomRightRadius,s.borderBottomLeftRadius],
                  icons:Array.from(b.querySelectorAll('svg'), box)}
              }
              return cols.map(col=>Array.from(col.querySelectorAll(window.primaryOnly?'button':'.fui-SplitButton'),el=>({
                box:box(el),buttons:window.primaryOnly?[button(el)]:Array.from(el.querySelectorAll('button'),button),
              })))
            })
            assert.equal(groups.length,3)
            if (messageActions) assert.equal(await page.locator('.fui-MessageBarActions > [data-column]').count(),3)
            for (const [j,group] of groups.entries()) {
              assert.equal(group.length,toolbar?9:wrapping?7:12)
              for (const {box,buttons} of group) {
                assert.equal(buttons.length,primaryOnly?1:2)
                assert.ok(buttons.every(b=>b.dir===[direction,'ltr','rtl'][j]))
                if (!primaryOnly) assert.equal(buttons[1].label,buttons[0].label+' options')
                assert.ok(box.y+box.height+4<=(toolbar?700:620))
              }
            }
            states.push({direction,hashes,groups})
          }
          assert.deepEqual(states[0].groups,states[2].groups)
          fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
          break
        } catch (error) {
          if (attempt === 3 || !error.message.startsWith('Unstable Web capture:')) throw error
          console.warn(key, attempt, error.message)
        } finally {
          await page.close()
        }
      }
    }
  } finally {
    await browser.close()
  }
}
run().catch(error=>{console.error(error);process.exitCode=1})
