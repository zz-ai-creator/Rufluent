const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const version = JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['app.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function capture(){
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    const report = {version,browser:browser.version(),cases:{}}
    for(const key of ['Tab','Shift+Tab']){
      for(const path of [[],['Space'],['Space','ArrowDown']]){
        const page = await browser.newPage()
        await page.setContent('<main></main><button>After</button>')
        await page.addScriptTag({content:code})
        await page.locator('select').focus()
        const steps = report.cases[[...path,key].join(' ')] = []
        for(const action of [...path,key,...(path.length ? [key] : [])]){
          await page.keyboard.press(action)
          await page.waitForTimeout(150)
          const snapshot = await page.locator('select').evaluate(s=>({
            value:s.value,open:s.matches(':open'),events:window.events,
            focus:document.activeElement.getAttribute('aria-label')||document.activeElement.innerText
          }))
          steps.push({action,...snapshot})
        }
        console.log([...path,key].join(' '),steps.map(s=>[s.focus,s.value,s.open,s.events.length]))
        await page.close()
      }
    }
    fs.mkdirSync('../../.local/m10',{recursive:true})
    fs.writeFileSync('../../.local/m10/select-tab.json',JSON.stringify(report,null,2))
  }finally{await browser.close()}
}
capture().catch(error=>{console.error(error);process.exitCode=1})
