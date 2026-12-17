const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['variants.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const theme of ['light','dark']) for(const variant of ['plain','readonly','empty','invalid']){
      const page=await browser.newPage({viewport:{width:360,height:240}})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(f=>window.fixture=f,{theme,size:'medium',label:'Alex',mode:'Auto',
        readOnly:variant==='readonly',empty:variant==='empty',invalid:variant==='invalid'})
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      await page.locator('button').focus()
      const trace=[]
      for(const key of ['Tab','x','Control+z']){
        await page.keyboard.press(key)
        const state=await page.locator('input').evaluate(n=>({
          value:n.value,selection:n.value.slice(n.selectionStart,n.selectionEnd),
          readOnly:n.readOnly,invalid:n.getAttribute('aria-invalid')==='true',placeholder:n.placeholder,
          color:getComputedStyle(n,'::placeholder').color,events:window.events,focused:n===document.activeElement
        }))
        assert.ok(state.focused)
        trace.push({key,...state})
      }
      report.cases[theme+'-'+variant]=trace
      console.log(theme,variant,trace[0].color,trace[0].selection,trace[1].value)
      await page.close()
    }
    fs.writeFileSync('../../catalog/editor-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
