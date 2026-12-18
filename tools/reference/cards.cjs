const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['cards.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text

async function run(){
  const root='../../target/cards'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try {
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:400,height:480},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(s=>window.scheme=s,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Card')
      const hashes=await capture(page,root+'/'+key+'.png')
      const boxes=await page.evaluate(()=>{
        const rect=node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const list=sel=>Array.from(document.querySelectorAll(sel),rect)
        return {cards:list('.fui-Card'),headers:list('.fui-CardHeader'),footer:list('.fui-CardFooter'),
          preview:list('.fui-CardPreview'),logo:list('.fui-CardPreview__logo'),
          content:Object.fromEntries(Array.from(document.querySelectorAll('button,span:not(button span)'))
            .filter(n=>n.textContent).map(n=>[n.textContent,rect(n)]))}
      })
      assert.equal(boxes.cards.length,4)
      const trace=[]
      for (const input of ['Tab','Enter','Tab','Space','Tab','Tab','Tab','Tab','Tab','Shift+Tab']){
        await page.keyboard.press(input)
        trace.push(await page.evaluate(key=>({key,focus:document.activeElement.textContent,actions:window.actions.slice()}),input))
      }
      await page.getByRole('button',{name:'Edit'}).click()
      trace.push(await page.evaluate(()=>({click:'Edit',focus:document.activeElement.textContent,actions:window.actions.slice()})))
      report.cases[key]={hashes,boxes,trace}
      await page.close()
    }
    fs.writeFileSync('../../target/cards-react.json',JSON.stringify(report,null,2)+'\n')
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error); process.exitCode=1})
