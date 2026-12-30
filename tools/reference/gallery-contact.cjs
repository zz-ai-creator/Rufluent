const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['gallery-contact.jsx'], bundle:true, write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/gallery-contact-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true,
    args:['--disable-partial-raster','--num-raster-threads=1','--run-all-compositor-stages-before-draw']})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({locale:'en-US', viewport:{width:620,height:200},
        deviceScaleFactor:scale, reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#review-contact')
      const cdp = await page.context().newCDPSession(page)
      const clear = page.getByRole('button',{name:'Clear fields'})
      const states = []
      for(const i of [1,8,13,15,23]){
        if(i===8){
          await clear.focus()
          await page.keyboard.press('Tab')
          assert.equal(await page.evaluate(()=>document.activeElement.value),'optional')
          await page.keyboard.press('ArrowRight')
        }
        if(i===13){
          await page.keyboard.press('Tab')
          await page.keyboard.type('Ada')
        }
        if(i===15) await clear.click()
        if(i===23){
          await page.getByText('Required',{exact:true}).click()
          await page.getByText('Optional',{exact:true}).click()
          await page.getByRole('button',{name:'Cards'}).click()
          assert.equal(await page.locator('#review-contact').count(),0)
          await page.getByRole('button',{name:'Fields',exact:true}).click()
          await page.waitForSelector('#review-contact')
        }
        await settle(page)
        const hashes = await capture(page,root+'/'+key+'-'+i+'.png')
        const ui = await page.evaluate(()=>{
          const fields = ['section','#contact-label','[role=radiogroup]','input[value=optional]','input[value=required]',
            '#review-contact','#contact-hint,#contact-error']
          const boxes = fields.map(selector=>{
            const e=document.querySelector(selector)
            const {width,height,x,y}=e.getBoundingClientRect()
            const {fontSize,fontWeight,lineHeight,color,backgroundColor,borderTopColor}=getComputedStyle(e)
            return {selector,x,y,width,height,fontSize,fontWeight,lineHeight,color,backgroundColor,borderTopColor}
          })
          const el=document.querySelector('#review-contact')
          return {boxes,value:el.value,required:el.required||el.getAttribute('aria-required')==='true',
            invalid:el.getAttribute('aria-invalid')==='true',description:el.getAttribute('aria-describedby'),
            policy:document.querySelector(':checked').value,focused:document.activeElement===el,
            radioFocus:document.activeElement===document.querySelector('input[value=required]')}
        })
        const {nodes} = await cdp.send('Accessibility.getFullAXTree')
        const ax = nodes.filter(n=>!n.ignored && ['textbox','radio','radiogroup','alert'].includes(n.role.value))
        assert.equal(ui.policy,[8,13].includes(i)?'required':'optional')
        assert.equal(ui.value,i===13?'Ada':'')
        assert.equal(ui.focused,i===13)
        assert.equal(ui.invalid,i===8)
        states.push({i,hashes,ui,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states}))
      await page.close()
      console.log(key,states.length)
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
