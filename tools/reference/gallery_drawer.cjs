const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
const code=require('esbuild').buildSync({
  entryPoints:['overlay_drawers.jsx'],bundle:true,write:false
}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const keyboard of [false,true]){
      const page=await browser.newPage({offline:true,viewport:{width:880,height:640}})
      await page.setContent('<div id="app"></div>')
      await page.addScriptTag({content:code})
      await page.evaluate(()=>window.mount('review',{position:'end',gallery:true}))
      await page.waitForTimeout(100)
      if(keyboard){
        await page.keyboard.press('Tab')
        await page.waitForTimeout(100)
        assert.equal(await page.evaluate(()=>document.activeElement.innerText),'Open')
        await page.keyboard.press('Enter')
      }else await page.evaluate(()=>document.querySelector('#app button').click())
      const focus=()=>page.evaluate(()=>document.activeElement===document.body?null:document.activeElement.innerText)
      await page.waitForTimeout(450)
      const seen=[await focus()]
      for(const key of ['Tab','Escape','Tab','Shift+Tab']){
        await page.keyboard.press(key)
        await page.waitForTimeout(key==='Escape'?450:100)
        seen.push(await focus())
      }
      console.log(keyboard,seen)
      assert.deepEqual(seen,['Close','Save',null,'View notifications','Back to cards'])
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
