const fs=require('node:fs')
const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const tests=JSON.parse(fs.readFileSync('../../examples/fields/keys.json'))
const code=require('esbuild').buildSync({entryPoints:['app.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),tests:{}}
  try{
    for(const [name,keys] of Object.entries(tests)){
      const page=await browser.newPage()
      await page.setContent('<main></main>')
      await page.addScriptTag({content:code})
      await page.waitForSelector('select')
      // Start both implementations at the first editable field in the tab order.
      await page.locator('button').focus()
      const trace=[]
      for(const key of keys){
        await page.keyboard.press(key)
        await page.waitForTimeout(100)
        trace.push(await page.evaluate(()=>{
          const node=document.querySelector('select')
          return {focus:document.activeElement.tagName,value:node.value,open:node.matches(':open'),events:window.events}
        }))
      }
      assert.equal(trace[1].focus,'SELECT')
      assert.equal(trace.at(-1).focus,'SELECT')
      report.tests[name]={keys,trace}
      await page.close()
    }
    fs.mkdirSync('../../.local/m10',{recursive:true})
    fs.writeFileSync('../../.local/m10/keys-react.json',JSON.stringify(report,null,2))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
