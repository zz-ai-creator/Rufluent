const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['split-button.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/split-button'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:280,height:440},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const key=scheme+'-'+scale
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('button').evaluateAll(nodes=>nodes.map(el=>{
        function box(node){
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const style=getComputedStyle(el)
        return {label:el.getAttribute("aria-label")||el.innerText,box:box(el),left:style.borderLeftWidth,right:style.borderRightColor,radius:style.borderRadius,arrow:el.querySelector("svg")&&box(el.querySelector('.fui-MenuButton__menuIcon')),
          fill:style.backgroundColor,stroke:style.borderTopColor,ink:style.color,
          expanded:el.getAttribute('aria-expanded')==='true',disabled:el.disabled}
      }))
      assert.equal(rows.length,20)
      const glyph=await page.locator('svg').first().evaluate(el=>el.outerHTML)
      const trace=[]
      for(const input of ['Tab','Enter','Tab','Enter','ArrowDown','Enter','Space','Escape','Tab']){
        await page.keyboard.press(input)
        await require('./stable.cjs').settle(page)
        trace.push(await page.evaluate(key=>({key,focus:document.activeElement.getAttribute("aria-label")||document.activeElement.innerText,
          expanded:document.querySelectorAll('button')[1].getAttribute('aria-expanded')==='true',
          commands:window.commands.slice()}),input))
      }
      assert.deepEqual(trace.at(-1).commands,['Run','Save'])
      report.cases[key]={hashes,rows,glyph,trace}
      await page.close()
    }
    fs.writeFileSync('../../target/split-button/split-button-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
