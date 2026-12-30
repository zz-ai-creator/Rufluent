const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['labels.jsx'],bundle:true,minify:true,write:false}).outputFiles[0].text
async function run(){
  const root = fs.mkdtempSync('../../target/rust/labels-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:320,height:360},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('label')
      const frames = await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      const rows = await page.evaluate(()=>Array.from(document.querySelectorAll('.fui-Label'),el=>{
        const css=getComputedStyle(el)
        const {x,y,width,height}=el.getBoundingClientRect()
        return {label:el.firstChild.textContent,x,y,width,height,fontSize:parseFloat(css.fontSize),lineHeight:parseFloat(css.lineHeight),fontWeight:Number(css.fontWeight)}
      }))
      assert.equal(rows.length,9)
      assert(rows.every(r=>r.y+r.height<=360))
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2))
      assert.deepEqual(await page.locator('label span[aria-hidden=true]').allTextContents(),['*','*','*','+','!'])
      await page.getByText('Account',{exact:true}).click()
      await page.keyboard.type('AB')
      assert.deepEqual(await page.evaluate(()=>[document.activeElement.id,document.activeElement.value]),['account','AB'])
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
